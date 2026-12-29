# Synthetic Course Prerequisite and Eligibility Policy

**Document ID:** POL-PREREQ-02  
**Category:** Regulations  
**Authority:** Fictional Northbridge University, synthetic demonstration dataset, revision 1.0  
**Status:** Fictional educational material. Not an official university policy.

## Purpose of prerequisites

A prerequisite is a course that must have been successfully passed **before** a student takes a dependent course. Being enrolled in a prerequisite during the same semester does not satisfy this rule in DegreeForge's synthetic model. A failed course also does not satisfy a prerequisite. Credits, catalog availability, and timetable rules are additional independent eligibility checks.

## Core technical dependencies

**Data Structures (`CS201`)** requires Object-Oriented Programming (`CS102`). **Design & Analysis of Algorithms (`CS302`)** requires Data Structures (`CS201`). **Artificial Intelligence (`AI310`)** requires both Data Structures (`CS201`) and Probability and Statistics (`MA202`). The sample student has already passed `CS102` and `MA202`, but has failed `CS201`, so she must retake and pass Data Structures before registering in Algorithms or Artificial Intelligence.

**Machine Learning (`AI401`)** requires Artificial Intelligence (`AI310`) and Linear Algebra (`MA201`). Both prerequisites must have been passed in previous semesters. **Operating Systems (`CS270`)** requires Computer Architecture (`CS150`). **Computer Networks (`CS331`)** requires Operating Systems (`CS270`). **Cloud Computing (`CS440`)** requires Computer Networks (`CS331`).

## Practice, laboratory and project dependencies

**Database Systems Lab (`CS221`)** requires Database Systems (`CS220`) to have been completed in an earlier semester. **Operating Systems Lab (`CS271`)** requires Operating Systems (`CS270`). **Networks Lab (`CS332`)** requires Computer Networks (`CS331`). This demo deliberately uses strict previous-semester prerequisites; it does not implement co-requisite laboratory registrations.

**Final Year Project I (`SE401`)** requires Software Engineering Practice (`SE210`) and Algorithms (`CS302`). **Final Year Project II (`SE402`)** requires Final Year Project I (`SE401`). Consequently, delaying `CS201` can delay `CS302`, `SE401`, and finally `SE402`. **Professional Elective (`EL401`)** and **Internship Preparation (`IN401`)** require Software Engineering Practice (`SE210`).

## Eligibility explanation

For each requested course, explain all unmet prerequisites by their course codes. Separately report whether the course is offered in the selected semester and whether its scheduled meeting time clashes with another selection. Eligibility for a course is not the same as permission to exceed a credit-hour limit. The structured catalog, not generated prose, is authoritative for the actual checks.
