FROM python:3.7.5-slim

RUN mkdir -p /var/app/flask_app
WORKDIR /var/app/flask_app

COPY requirements.txt /var/app/flask_app
# Upgrade pip first to avoid build issues with older pip
RUN python -m pip install --no-cache-dir --upgrade pip \
 && pip install --no-cache-dir -r requirements.txt

COPY . /var/app/flask_app
ENV FLASK_APP app.py

# Run on port 5001
CMD exec gunicorn -w 1 -b :5001 app:app
