# Crowdfunding Application

This is a crowdfunding application built with Django, JavaScript, and Bootstrap. It allows users to create and manage funding campaigns, make donations, and provides an administrative interface for validating requests and payments.

## Setup and Run

To get the project up and running on your local machine, follow these steps:

```bash
uv sync
source .venv/bin/activate
python manage.py migrate
# python manage.py createsuperuser
daphne -p 8000 server.asgi:application
```

## To Do

- Run the site and create accounts for all 3 user types. Add a new campaign as a seeker and make a donation as a patron. Validate the donation as an admin.
- Add tagging to comments and chat messages using the django-sitecats library https://django-sitecats.readthedocs.io/en/latest/. Do not use another tagging library.
  - The admin should be able to manage tags.
  - Seekers and patrons should be able to tag their comments and chat messages.
  - Add unit tests to verify that tagging works as expected.

Notes:
- Your solution will be judged based on readability, correctness and concision.
- This task should not take more than 1-2 hours.


## Submission
- Share a git diff of your changes.
- Do NOT make your changes publicly available on GitHub or any other public platform.

```
git diff > submission_name@example.com.diff
```