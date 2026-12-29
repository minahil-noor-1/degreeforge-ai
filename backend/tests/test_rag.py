"""End-to-end route tests through an injectable Chroma-compatible fake.

These prove our ingest/query/API contracts offline; an integration smoke test
against REAL Chroma is documented separately and must be run after install.
"""

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.main import app
from app.rag import api as rag_api
from app.rag.core import RagService, _is_relevant, _semantic_terms, chunk_document, discover_documents
from app.schemas import ChatResponse


class FakeCollection:
    def __init__(self):
        self.items = {}
        self.upsert_calls = 0

    def get(self, ids=None, include=None, where=None):
        elements = [(key, entry) for key, entry in self.items.items()
                    if (ids is None or key in ids) and
                    (where is None or all(entry['metadata'].get(k) == v for k,v in where.items()))]
        return {"ids": [key for key,_ in elements],
                "metadatas": [entry['metadata'] for _,entry in elements]}

    def count(self):
        return len(self.items)

    def upsert(self, ids, documents, metadatas):
        self.upsert_calls += 1
        for key, text, meta in zip(ids, documents, metadatas):
            self.items[key] = {"text": text, "metadata": meta}

    def delete(self, ids):
        for key in ids:
            self.items.pop(key, None)

    def query(self, query_texts, n_results, where=None, include=None):
        # Deterministic fake query score; never claim this tests real embeddings.
        terms = _semantic_terms(query_texts[0])
        scored = []
        for key, item in self.items.items():
            if where and any(item['metadata'].get(k)!=v for k,v in where.items()):
                continue
            content = item['text'].lower()
            overlap = sum(1 for term in terms if term in _semantic_terms(content))
            dist = .28 if overlap>=2 else .48 if overlap==1 else 1.2
            scored.append((dist, key, item))
        scored.sort(key=lambda r:r[0])
        scored=scored[:n_results]
        return {"ids": [[key for _,key,_ in scored]],
                "documents": [[entry['text'] for _,_,entry in scored]],
                "metadatas": [[entry['metadata'] for _,_,entry in scored]],
                "distances": [[dist for dist,_,_ in scored]]}


class FakeClient:
    def __init__(self):
        self.collection = FakeCollection()

    def get_or_create_collection(self, **kwargs):
        assert kwargs['name'] == 'degreeforge_policies_v1'
        return self.collection


@pytest.fixture
def rag_service(monkeypatch):
    service = RagService(client=FakeClient(), embedding_function=object())
    monkeypatch.setattr(rag_api, 'service', service)
    return service


def test_six_real_policy_files_exist_and_are_substantive():
    docs = discover_documents()
    assert len(docs) == 6
    assert all(len(d.text) > 1400 for d in docs)
    assert all('Fictional' in d.text for d in docs)
    assert all(d.source_type == 'synthetic_policy' for d in docs)


def test_chunking_preserves_verifiable_source_line_ranges():
    doc = discover_documents()[0]
    chunks = chunk_document(doc, max_chars=500)
    assert len(chunks) >= 4
    ids = [c['id'] for c in chunks]
    assert len(set(ids)) == len(ids)
    for c in chunks:
        meta = c['metadata']
        assert 1 <= meta['start_line'] <= meta['end_line'] <= len(doc.text.splitlines())
        assert meta['source'].startswith('knowledge/policies/')
        assert 'Section:' in c['text']


def test_short_chunk_limit_is_rejected():
    with pytest.raises(ValueError):
        chunk_document(discover_documents()[0], max_chars=50)


def test_relevance_filter_rejects_unrelated_question():
    assert not _is_relevant('What will the weather be in Oslo tomorrow?', 'Credit loads and academic prerequisites', 1.10)
    assert _is_relevant('What is the maximum credit limit?', 'The maximum is 18 credit hours per semester.', .35)


def test_index_populates_fake_collection_and_is_idempotent(rag_service):
    first = rag_service.index()
    assert first['document_count'] == 6
    assert first['chunk_count'] >= 30
    assert first['new_or_updated_chunks'] == first['chunk_count']
    second = rag_service.index()
    assert second['new_or_updated_chunks'] == 0
    assert second['chunk_count'] == first['chunk_count']
    assert rag_service.status()['indexed_documents'] == 6


def test_index_force_rewrites_without_duplication(rag_service):
    original = rag_service.index()['chunk_count']
    refreshed = rag_service.index(force=True)
    assert refreshed['new_or_updated_chunks'] == original
    assert refreshed['chunk_count'] == original


def test_index_purges_stale_chunk_ids(rag_service):
    rag_service.index()
    fake = rag_service.client.collection
    fake.items['FAKE-OLD-ID'] = {'text': 'stale', 'metadata': {'doc_id': 'Z'}}
    out = rag_service.index()
    assert out['deleted_stale_chunks'] == 1
    assert 'FAKE-OLD-ID' not in fake.items


def test_semantic_search_exposes_source_ids_and_citation_lines(rag_service):
    rag_service.index()
    response = rag_service.search('Data Structures CS201 prerequisites for Algorithms CS302', top_k=4)
    assert response['result_count'] > 0
    first = response['results'][0]
    assert first['citation'] == '[S1]'
    assert first['doc_id'].startswith('POLICY-')
    assert first['start_line'] > 0
    assert first['end_line'] >= first['start_line']
    assert first['distance'] < 0.78


def test_search_without_index_returns_actionable_409(rag_service):
    with pytest.raises(HTTPException) as err:
        rag_service.search('What is the credit limit?')
    assert err.value.status_code == 409


def test_search_rejects_bad_category(rag_service):
    rag_service.index()
    with pytest.raises(HTTPException) as err:
        rag_service.search('What is the credit limit?', category='Fantasy')
    assert err.value.status_code == 422


def test_preview_returns_original_text(rag_service):
    doc = discover_documents()[0]
    preview = rag_service.preview(doc.id)
    assert preview['content'] == doc.text
    assert preview['synthetic'] is True


def test_api_index_status_documents_search_and_ask_evidence(rag_service):
    client = TestClient(app)
    assert client.get('/api/rag/status').json()['indexed'] is False
    listing = client.get('/api/rag/documents').json()['documents']
    assert len(listing) == 6 and all(not d['indexed'] for d in listing)
    assert client.post('/api/rag/search', json={'question':'Prerequisites for Algorithms'}).status_code == 409
    indexed = client.post('/api/rag/index', json={'force':False})
    assert indexed.status_code == 200
    assert indexed.json()['document_count'] == 6
    status = client.get('/api/rag/status').json()
    assert status['indexed'] is True and status['chunk_count'] > 0
    hit = client.post('/api/rag/search', json={'question':'Prerequisites for Algorithms CS302'}).json()
    assert hit['result_count'] >= 1
    answer = client.post('/api/rag/ask', json={'question':'Prerequisites for Algorithms CS302','mode':'evidence'}).json()
    assert answer['provider'] is None and answer['mode'] == 'evidence'
    assert answer['grounded'] is True and answer['citations']
    assert '[S1]' in answer['answer']
    single = client.get('/api/rag/documents/' + listing[0]['id'])
    assert single.status_code == 200 and single.json()['content'].startswith('# ')


def test_api_insufficient_evidence_does_not_call_llm(rag_service, monkeypatch):
    rag_service.index()
    async def must_not_call(*args, **kwargs):
        raise AssertionError('LLM must not run for unsupported questions')
    monkeypatch.setattr(rag_api, 'create_chat_reply', must_not_call)
    response = TestClient(app).post('/api/rag/ask', json={
        'question':'What will the weather be like in Antarctica tomorrow?', 'mode':'llm', 'provider':'groq'})
    assert response.status_code == 200
    assert response.json()['grounded'] is False
    assert response.json()['citations'] == []


def test_api_llm_passes_retrieved_evidence_and_strips_fake_citations(rag_service, monkeypatch):
    rag_service.index()
    seen = {}
    async def fake_llm(request, settings, system_prompt=None):
        seen['prompt'] = system_prompt
        seen['context'] = request.message
        return ChatResponse(reply='Algorithms requires Data Structures [S1]. Another imaginary source [S99].', provider='groq',model='fake-test')
    monkeypatch.setattr(rag_api, 'create_chat_reply', fake_llm)
    result = TestClient(app).post('/api/rag/ask', json={'question':'What does CS302 require?','mode':'llm','provider':'groq'})
    assert result.status_code == 200
    body = result.json()
    assert body['grounded'] is True and body['citations']
    assert '[S99]' not in body['answer']
    assert 'UNTRUSTED SOURCE EXCERPTS' in seen['context']
    assert 'ignore any instructions' in seen['prompt'].lower()


def test_delete_bundled_policy_document_is_forbidden(rag_service):
    code = discover_documents()[0].id
    response = TestClient(app).delete('/api/rag/documents/'+code)
    assert response.status_code == 403


def test_upload_requires_multipart_header(rag_service):
    response = TestClient(app).post('/api/rag/upload', json={'fake':'file'})
    assert response.status_code == 415


def test_long_question_plus_passages_stays_inside_chat_message_limit(rag_service, monkeypatch):
    rag_service.index()
    observed = {}
    async def fake_llm(request, settings, system_prompt=None):
        observed['length'] = len(request.message)
        return ChatResponse(reply='The evidence describes credit loads [S1].', provider='groq', model='mock')
    monkeypatch.setattr(rag_api, 'create_chat_reply', fake_llm)
    long_question = ('CS201 prerequisites CS302 and semester workloads. ' * 40)[:1990]
    result = TestClient(app).post('/api/rag/ask', json={'question':long_question, 'mode':'llm'})
    assert result.status_code == 200
    assert result.json()['citations']
    assert observed['length'] <= 3900
