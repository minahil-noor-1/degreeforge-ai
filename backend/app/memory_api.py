"""HTTP interface for local student memory with explicit profile/session boundaries."""
from __future__ import annotations

from typing import Literal
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from .memory_store import MemoryStore
from .public_demo import PUBLIC_DEMO

router = APIRouter(prefix='/api/memory', tags=['Local Persistent Memory — Phase 6'])


def get_store():
    return MemoryStore()


class CreateProfile(BaseModel):
    display_name: str = Field(default='Demo learner', min_length=1, max_length=80)
    preferred_credit_limit: int | None = Field(default=None, ge=3, le=18)
    study_goal: str = Field(default='', max_length=300)
    study_notes: str = Field(default='', max_length=700)


class UpdateProfile(BaseModel):
    display_name: str | None = Field(default=None, min_length=1, max_length=80)
    preferred_credit_limit: int | None = Field(default=None, ge=3, le=18)
    study_goal: str | None = Field(default=None, max_length=300)
    study_notes: str | None = Field(default=None, max_length=700)


class CreateSession(BaseModel):
    title: str = Field(default='New conversation', min_length=1, max_length=80)


@router.get('/status')
def status():
    return {'enabled': True, 'backend': 'sqlite3', 'persistence': 'temporary isolated browser workspace' if PUBLIC_DEMO else 'local durable file',
            'short_term': 'saved turns scoped to one session',
            'long_term': 'explicit student preferences shared across sessions',
            'authentication': False, 'warning': 'Anonymous browser workspace; temporary, not encrypted. Use fictional data only.' if PUBLIC_DEMO else 'Local single-user demonstration; do not expose this API publicly.'}


@router.post('/profiles', status_code=201)
def create_profile(payload: CreateProfile, store: MemoryStore=Depends(get_store)):
    return store.create_profile(**payload.model_dump())


@router.get('/profiles/{profile_id}')
def get_profile(profile_id: str, store: MemoryStore=Depends(get_store)):
    return store.get_profile(profile_id)


@router.patch('/profiles/{profile_id}')
def update_profile(profile_id: str, payload: UpdateProfile, store: MemoryStore=Depends(get_store)):
    return store.update_profile(profile_id, payload.model_dump(exclude_unset=True))


@router.delete('/profiles/{profile_id}')
def delete_profile(profile_id: str, store: MemoryStore=Depends(get_store)):
    return store.delete_profile(profile_id)


@router.get('/profiles/{profile_id}/stats')
def stats(profile_id: str, store: MemoryStore=Depends(get_store)):
    return store.stats(profile_id)


@router.post('/profiles/{profile_id}/sessions', status_code=201)
def new_session(profile_id: str, payload: CreateSession, store: MemoryStore=Depends(get_store)):
    return store.create_session(profile_id, payload.title)


@router.get('/profiles/{profile_id}/sessions')
def sessions(profile_id: str, store: MemoryStore=Depends(get_store)):
    return {'sessions': store.list_sessions(profile_id)}


@router.get('/profiles/{profile_id}/sessions/{session_id}/messages')
def messages(profile_id: str, session_id: str, store: MemoryStore=Depends(get_store)):
    return {'messages': store.get_messages(profile_id, session_id, limit=200)}


@router.delete('/profiles/{profile_id}/sessions/{session_id}')
def delete_session(profile_id: str, session_id: str, store: MemoryStore=Depends(get_store)):
    return store.delete_session(profile_id, session_id)
