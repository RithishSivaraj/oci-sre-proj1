# A small official base image with python 3.12.
FROM python:3.12-slim

WORKDIR /app

# copying only the app code, leaving out the rest of the repo
COPY app.py .

# setting a version at build time and passing to the app during runtime.
ARG APP_VERSION=dev

# using PYTHONBUFFERED=1 to send output to the dockers logs ASAP.
ENV APP_VERSION=$APP_VERSION PYTHONBUFFERED=1

# Running as a non-root user to only allow limited privileges to a compromised app.
RUN useradd -r appuser
USER appuser

# Documenting the port only
EXPOSE 8080

# An Exec form, so python runs as PID 1 and receives SIGTERM from docker stop directly.
CMD ["python", "app.py"]