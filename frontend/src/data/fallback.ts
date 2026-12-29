import type { Dashboard, KnowledgeDocument } from '../types'

// Offline, clearly-labeled preview. Live planning is done by the Python API.
export const fallbackDashboard: Dashboard = {
  "demo": true,
  "student": {
    "name": "Ayesha Khan",
    "initials": "AK",
    "program": "BS Software Engineering (Synthetic)",
    "semester": 6,
    "credits_earned": 80,
    "credits_required": 128,
    "cgpa": 3.25,
    "courses_remaining": 18
  },
  "momentum": [
    {
      "term": "S1",
      "gpa": 2.65
    },
    {
      "term": "S2",
      "gpa": 2.92
    },
    {
      "term": "S3",
      "gpa": 3.05
    },
    {
      "term": "S4",
      "gpa": 3.25
    }
  ],
  "roadmap": [
    {
      "semester": "Semester 6",
      "credits": 18,
      "courses": [
        {
          "name": "Data Structures",
          "code": "CS201",
          "credits": 3,
          "tone": "amber"
        },
        {
          "name": "Operating Systems",
          "code": "CS270",
          "credits": 3,
          "tone": "blue"
        },
        {
          "name": "Software Engineering Practice",
          "code": "SE210",
          "credits": 3,
          "tone": "blue"
        },
        {
          "name": "Database Systems",
          "code": "CS220",
          "credits": 3,
          "tone": "blue"
        },
        {
          "name": "Technical Elective I",
          "code": "EL301",
          "credits": 3,
          "tone": "blue"
        },
        {
          "name": "University Elective",
          "code": "EL320",
          "credits": 3,
          "tone": "blue"
        }
      ]
    },
    {
      "semester": "Semester 7",
      "credits": 17,
      "courses": [
        {
          "name": "Design & Analysis of Algorithms",
          "code": "CS302",
          "credits": 3,
          "tone": "blue"
        },
        {
          "name": "Computer Networks",
          "code": "CS331",
          "credits": 3,
          "tone": "blue"
        },
        {
          "name": "Artificial Intelligence",
          "code": "AI310",
          "credits": 3,
          "tone": "blue"
        },
        {
          "name": "Professional Elective",
          "code": "EL401",
          "credits": 3,
          "tone": "blue"
        },
        {
          "name": "Internship Preparation",
          "code": "IN401",
          "credits": 3,
          "tone": "violet"
        },
        {
          "name": "Database Systems Lab",
          "code": "CS221",
          "credits": 1,
          "tone": "blue"
        },
        {
          "name": "Operating Systems Lab",
          "code": "CS271",
          "credits": 1,
          "tone": "blue"
        }
      ]
    },
    {
      "semester": "Semester 8",
      "credits": 10,
      "courses": [
        {
          "name": "Final Year Project I",
          "code": "SE401",
          "credits": 3,
          "tone": "violet"
        },
        {
          "name": "Cloud Computing",
          "code": "CS440",
          "credits": 3,
          "tone": "blue"
        },
        {
          "name": "Machine Learning",
          "code": "AI401",
          "credits": 3,
          "tone": "blue"
        },
        {
          "name": "Networks Lab",
          "code": "CS332",
          "credits": 1,
          "tone": "blue"
        }
      ]
    },
    {
      "semester": "Semester 9",
      "credits": 3,
      "courses": [
        {
          "name": "Final Year Project II",
          "code": "SE402",
          "credits": 3,
          "tone": "violet"
        }
      ]
    }
  ]
}

export const fallbackDocuments: KnowledgeDocument[] = [
  { id: 'doc-1', title: 'Degree Curriculum', tag: 'Curriculum', pages: 12, description: 'Course structure, credits and degree completion requirements.' },
  { id: 'doc-2', title: 'Course Prerequisites', tag: 'Academics', pages: 8, description: 'Prerequisite dependencies and course registration constraints.' },
  { id: 'doc-3', title: 'Credit Hour Policy', tag: 'Regulations', pages: 6, description: 'Semester load limits and academic standing scenarios.' },
  { id: 'doc-4', title: 'Retake Regulations', tag: 'Regulations', pages: 7, description: 'Retake eligibility and failed-course recovery scenarios.' },
  { id: 'doc-5', title: 'Semester Offerings', tag: 'Schedule', pages: 10, description: 'Illustrative course availability and timetable patterns.' },
  { id: 'doc-6', title: 'Graduation Guidelines', tag: 'Graduation', pages: 9, description: 'Final-year milestones and graduation-check requirements.' },
]
