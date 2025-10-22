# BigQuery to Cloud SQL Data Transfer API

This project provides a simple Flask API to transfer data from a BigQuery table to a Cloud SQL for PostgreSQL table. The application is designed to be deployed as a container on Cloud Run.

## Project Structure

- `app/main.py`: The main Flask application file.
- `app/requirements.txt`: Python dependencies.
- `app/Dockerfile`: Dockerfile for containerizing the application.
- `README.md`: This file.

## Prerequisites

- Google Cloud SDK installed and configured.
- Docker installed.
- A Google Cloud project with the following APIs enabled:
  - BigQuery API
  - Cloud SQL Admin API
  - Cloud Run Admin API
- A BigQuery dataset and table with some data.
- A Cloud SQL for PostgreSQL instance.

## Setup

### Environment Variables

The application is configured using environment variables. Create a `.env` file in the root of the project with the following variables:

```
BQ_PROJECT_ID="your-gcp-project-id"
BQ_DATASET_ID="your-bigquery-dataset-id"
BQ_TABLE_ID="your-bigquery-table-id"

DB_INSTANCE_CONNECTION_NAME="your-gcp-project-id:your-region:your-instance-id"
DB_NAME="your-postgres-db-name"
DB_USER="your-postgres-db-user"
DB_PASSWORD="your-postgres-db-password"
DB_TABLE_NAME="your-destination-table-name"
```

### Local Development

1. **Install dependencies:**
   ```bash
   pip install -r app/requirements.txt
   ```

2. **Set environment variables:**
   ```bash
   export $(cat .env | xargs)
   ```

3. **Run the application:**
   ```bash
   python app/main.py
   ```

### Docker

1. **Build the Docker image:**
   ```bash
   docker build -t bq-to-cloudsql-transfer ./app
   ```

2. **Run the Docker container:**
   ```bash
   docker run -p 8080:8080 --env-file .env bq-to-cloudsql-transfer
   ```

## Deployment to Cloud Run

1. **Enable Artifact Registry:**
   ```bash
   gcloud services enable artifactregistry.googleapis.com
   ```

2. **Create a Docker repository:**
    ```bash
    gcloud artifacts repositories create your-repo-name --repository-format=docker \
        --location=your-region --description="Docker repository for BQ to Cloud SQL transfer"
    ```

3. **Configure Docker to use `gcloud` as a credential helper:**
    ```bash
    gcloud auth configure-docker your-region-docker.pkg.dev
    ```

4. **Build and push the image to Artifact Registry:**
   ```bash
   gcloud builds submit ./app --tag your-region-docker.pkg.dev/your-gcp-project-id/your-repo-name/bq-to-cloudsql-transfer:latest
   ```

5. **Deploy to Cloud Run:**
   ```bash
   gcloud run deploy bq-to-cloudsql-transfer \
       --image your-region-docker.pkg.dev/your-gcp-project-id/your-repo-name/bq-to-cloudsql-transfer:latest \
       --platform managed \
       --region your-region \
       --set-env-vars "BQ_PROJECT_ID=your-gcp-project-id" \
       --set-env-vars "BQ_DATASET_ID=your-bigquery-dataset-id" \
       --set-env-vars "BQ_TABLE_ID=your-bigquery-table-id" \
       --set-env-vars "DB_INSTANCE_CONNECTION_NAME=your-gcp-project-id:your-region:your-instance-id" \
       --set-env-vars "DB_NAME=your-postgres-db-name" \
       --set-env-vars "DB_USER=your-postgres-db-user" \
       --set-env-vars "DB_PASSWORD=your-postgres-db-password" \
       --set-env-vars "DB_TABLE_NAME=your-destination-table-name" \
       --allow-unauthenticated
   ```

## API Endpoint

- **URL:** `/transfer-data`
- **Method:** `POST`
- **Description:** Triggers the data transfer from BigQuery to Cloud SQL.
- **Example:**
  ```bash
  curl -X POST <your-cloud-run-url>/transfer-data
  ```
