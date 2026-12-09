# SkyCast – Weather Forecasting & Smart Trip Planner

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.x-3776AB?style=for-the-badge&logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/Django-Framework-092E20?style=for-the-badge&logo=django&logoColor=white" />
  <img src="https://img.shields.io/badge/JavaScript-ES6-F7DF1E?style=for-the-badge&logo=javascript&logoColor=black" />
  <img src="https://img.shields.io/badge/Open--Meteo-Weather%20API-4CAF50?style=for-the-badge" />
</p>

<p align="center">
  <strong>Experience Weather. Plan Smarter. Travel Better.</strong>
</p>

<p align="center">
  A Django-powered weather forecasting and intelligent trip planning web application providing real-time weather updates, air quality monitoring, personalized activity recommendations, and weather-aware travel planning.
</p>

---

## Overview

**SkyCast** is a weather forecasting and smart trip planning web application developed using Python and Django.

The application provides real-time weather information, including temperature, humidity, wind speed, precipitation, UV index, sunrise and sunset timings, and Air Quality Index (AQI).

Beyond traditional weather forecasting, SkyCast integrates weather intelligence with travel planning. Users can plan upcoming trips, explore destination weather conditions, receive personalized activity recommendations, and manage weather-related notifications.

The primary objective is to make weather information more interactive, accessible, and useful for everyday activities and travel decisions.

## Features

### Live Weather Forecasting
- Search weather information for cities worldwide.
- Real-time temperature and weather conditions.
- Feels-like temperature and humidity.
- Wind speed and wind direction.
- Cloud cover and atmospheric pressure.
- Hourly weather forecasts.
- Daily maximum and minimum temperatures.
- Sunrise and sunset timings.
- UV index and precipitation information.

### Air Quality Monitoring
- Air Quality Index (AQI).
- PM2.5 and PM10 information.
- Air quality awareness for outdoor activities.

### Dynamic Weather Visualization
- Animated day and night environments.
- Dynamic sunlight and cloud effects.
- Rainfall animations.
- Snowfall animations.
- Thunderstorm and lightning effects.
- Weather-responsive visual experience.

### Smart Activity Recommendations
- Weather-based outdoor activity suggestions.
- Walking, running, and exercise suitability.
- Outdoor safety recommendations.
- Recommendations based on temperature, precipitation, wind, and air quality.

### Smart Trip Planner
- Plan trips by destination and travel date.
- Add personal trip notes.
- View upcoming planned journeys.
- Explore destination weather forecasts.
- Get temperature and rain probability information.
- Receive weather-based clothing and travel gear suggestions.
- Manage and delete planned trips.

### Notification System
- Trip planning confirmation notifications.
- Day-1 trip reminders.
- Weekly trip update notifications.
- Notification management and read status.
- Optional browser push notification support.

### User Authentication
- User registration.
- Secure login and logout using Django authentication.
- Individual user profiles.
- Personalized saved city preferences.
- User-specific trip plans and notifications.

### Weather Search History
- Record successful weather searches.
- View previously searched cities.
- Access previous search information.
- Manage personal search history.

---

## Technology Stack

<p align="center">
  <img src="https://skillicons.dev/icons?i=python,django,html,css,js,sqlite,git,github,vscode" />
</p>

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Django | Web application framework |
| HTML5 | Website structure |
| CSS3 | Styling and animations |
| JavaScript | Interactive functionality |
| SQLite | Development database |
| Open-Meteo API | Weather forecasting data |
| Git | Version control |
| GitHub | Source code management |

## APIs & Data Sources

SkyCast uses the Open-Meteo platform to retrieve weather-related information.

| API | Function |
|---|---|
| Open-Meteo Geocoding API | Converts city names into geographical coordinates |
| Open-Meteo Forecast API | Provides current, hourly, and daily weather information |
| Open-Meteo Air Quality API | Provides AQI and particulate matter information |

**API Documentation:**

- [Weather Forecast API](https://open-meteo.com/en/docs)
- [Geocoding API](https://open-meteo.com/en/docs/geocoding-api)
- [Air Quality API](https://open-meteo.com/en/docs/air-quality-api)

**API Key Requirement:** The standard public Open-Meteo API endpoints used by this project do not require an API key.

---

## Application Screenshots

Add actual application screenshots below to showcase the user interface and functionality.

| Home Page | Weather Dashboard |
|---|---|
| Add Home Screenshot | Add Weather Screenshot |

| Smart Trip Planner | Search History |
|---|---|
| Add Trip Planner Screenshot | Add History Screenshot |

---

## Installation & Setup

Follow these instructions to run SkyCast on your local machine.

### Prerequisites

- Python 3.x
- pip
- Git
- Visual Studio Code (recommended)

### 1. Clone the Repository

```bash
git clone https://github.com/YOUR-USERNAME/SkyCast-Weather-Trip-Planner.git
```

### 2. Navigate to the Project Directory

```bash
cd SkyCast-Weather-Trip-Planner
```

Make sure you are inside the directory containing `manage.py`.

### 3. Create a Virtual Environment

```bash
python -m venv venv
```

### 4. Activate the Virtual Environment

**Windows:**

```powershell
venv\Scripts\activate
```

**macOS / Linux:**

```bash
source venv/bin/activate
```

### 5. Install Dependencies

```bash
pip install -r requirements.txt
```

### 6. Apply Database Migrations

```bash
python manage.py migrate
```

### 7. Run the Development Server

```bash
python manage.py runserver
```

### 8. Open the Application

```text
http://127.0.0.1:8000/
```

The SkyCast application should now be accessible locally.

---

## Project Structure

```text
SkyCast/
│
├── Weather/
│   ├── migrations/
│   ├── management/
│   │   └── commands/
│   │       └── process_weather_notifications.py
│   │
│   ├── templates/
│   │   └── Weather/
│   │       ├── Home.html
│   │       ├── Weather.html
│   │       ├── Login.html
│   │       ├── Register.html
│   │       ├── trip_planner.html
│   │       └── search_history.html
│   │
│   ├── static/
│   │   └── Weather/
│   │       └── sw.js
│   │
│   ├── models.py
│   ├── views.py
│   ├── urls.py
│   ├── recommendations.py
│   ├── weather_notifications.py
│   ├── admin.py
│   └── tests.py
│
├── WeatherForecasting/
│   ├── settings.py
│   ├── urls.py
│   ├── asgi.py
│   └── wsgi.py
│
├── manage.py
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

---

## Security & Configuration

- Store sensitive configuration values in environment variables.
- Never expose Django SECRET_KEY publicly.
- Disable DEBUG mode in production.
- Configure ALLOWED_HOSTS with trusted domains.
- Never commit private VAPID credentials to GitHub.
- Protect user-specific information through authentication and authorization.
- Use a production-ready database for deployment.

---

## Future Enhancements

- [ ] Interactive weather maps.
- [ ] Advanced weather analytics and visualization.
- [ ] AI-powered travel recommendations.
- [ ] Multi-city weather comparison.
- [ ] Improved long-term travel forecasting.
- [ ] Advanced weather alerts.
- [ ] Personalized travel itineraries.
- [ ] Enhanced mobile-first responsive experience.
- [ ] PostgreSQL production database.
- [ ] Automated testing and CI/CD integration.

---

## Project Objectives

1. Develop an interactive weather forecasting application using Django.
2. Integrate external weather APIs for real-time meteorological information.
3. Implement user authentication and personalized data management.
4. Develop an intelligent trip planning system using weather information.
5. Provide weather-aware activity and travel recommendations.
6. Apply full-stack web development, API integration, and database management concepts.

---

## Development & Learning

SkyCast was developed as an academic web development project, focusing on practical implementation of:

- Python and Django backend development.
- Database design and ORM operations.
- API integration and JSON data handling.
- Frontend development using HTML, CSS, and JavaScript.
- Authentication and session management.
- Dynamic web content and interactive interfaces.
- Git and GitHub version control.

---

## Contributors

**Developed by:**

- Vanshkumar Agrawal
- Roman Bhati

**Institution:** GLS University, Ahmedabad

**Academic Year:** 2026–2027

---

## License

This project is developed for academic and educational purposes.

An appropriate open-source license can be added when distribution rights for all included assets and dependencies have been confirmed.

---

<p align="center">
  <strong>SkyCast</strong>
  <br>
  Experience Weather. Plan Smarter. Travel Better.
  <br><br>
  Built with Python, Django, and modern web technologies.
</p>