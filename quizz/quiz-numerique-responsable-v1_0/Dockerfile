FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 QUIZ_DB=/data/quiz.db QUIZ_DIR=/app/quizzes
WORKDIR /app
COPY requirements.txt requirements-tests.txt ./
RUN pip install --no-cache-dir -r requirements.txt -r requirements-tests.txt
COPY app ./app
COPY quizzes ./quizzes
COPY tests ./tests
COPY pytest.ini ./
RUN useradd --create-home quiz && mkdir -p /data && chown quiz /data
USER quiz
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --retries=5 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/sante')"
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]
