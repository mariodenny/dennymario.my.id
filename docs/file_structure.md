
dennymario/
│
├── .venv/
├── app.py
├── config.py
├── extensions.py
├── requirements.txt
├── .env
├── .gitignore
│
├── database/
│   └── migrations/
│
├── modules/
│   │
│   ├── admin/
│   │   ├── __init__.py
│   │   │
│   │   ├── blog/
│   │   │   ├── __init__.py
│   │   │   ├── controller.py
│   │   │   ├── service.py
│   │   │   ├── repository.py
│   │   │   └── model.py
│   │   │
│   │   ├── analytics/
│   │   │   ├── __init__.py
│   │   │   ├── controller.py
│   │   │   ├── service.py
│   │   │   ├── repository.py
│   │   │   └── model.py
│   │   │
│   │   ├── projects/
│   │   │   ├── __init__.py
│   │   │   ├── controller.py
│   │   │   ├── service.py
│   │   │   ├── repository.py
│   │   │   └── model.py
│   │   │
│   │   └── profile/
│   │       ├── __init__.py
│   │       ├── controller.py
│   │       ├── service.py
│   │       ├── repository.py
│   │       └── model.py
│   │
│   └── public/
│       ├── __init__.py
│       ├── controller.py
│       ├── service.py
│       └── repository.py
│
├── templates/
│   ├── admin/
│   │   ├── base.html
│   │   ├── dashboard/
│   │   ├── blog/
│   │   ├── analytics/
│   │   ├── projects/
│   │   └── profile/
│   │
│   └── public/
│       ├── base.html
│       ├── home.html
│       ├── about.html
│       ├── projects/
│       ├── blog/
│       └── contact.html
│
├── static/
│   ├── css/
│   │   ├── admin/
│   │   └── public/
│   ├── js/
│   │   ├── admin/
│   │   └── public/
│   └── uploads/
│       ├── profile/
│       ├── projects/
│       └── blog/
│
└── instance/
    └── dennymario.db
