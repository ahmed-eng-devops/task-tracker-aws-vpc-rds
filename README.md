# Task Tracker API

A simple task tracker API. I made this project to practice more DevOps and AWS: building my own VPC by hand, using RDS instead of a database container, using ECR instead of Docker Hub, and using an IAM user.

```
git push  →  GitHub Actions  →  AWS ECR  →  AWS EC2  (connects to AWS RDS)
```

## Tech used

FastAPI, PostgreSQL, Docker, Docker Compose, GitHub Actions, AWS VPC, AWS EC2, AWS RDS, AWS ECR, AWS IAM

## Steps I followed

1. Made a simple API with FastAPI and PostgreSQL.
2. Wrote a Dockerfile and tested it with Docker Compose on my PC.
3. Pushed the code to GitHub.
4. Built my own VPC by hand: one public subnet, two private subnets, an internet gateway and route tables.
5. Made two security groups: one for the server, one for the database.
6. Created an RDS PostgreSQL database inside the private subnets.
7. Launched an EC2 server in the public subnet and installed Docker on it.
8. Deployed the app manually on EC2 first, pointing it at RDS, to make sure everything worked before automating it.
9. Created an ECR repository and pushed an image to it manually to see how it works.
10. Created an IAM user for GitHub Actions and an IAM role for EC2, so EC2 can access ECR without storing any keys on it.
11. Made a pipeline with GitHub Actions. On every push to `main` it builds the image, pushes it to ECR, connects to EC2 with SSH, and restarts the container with the new image.

## Run it on your PC

You need Docker installed.

```bash
git clone https://github.com/ahmed-eng-devops/task-tracker-aws-vpc-rds.git
cd task-tracker-aws-vpc-rds
cp .env.example .env
docker compose up -d --build
```

Then open `http://localhost:8000/health`.

## Project structure

```
.github/workflows/ci.yml     pipeline
app/                         FastAPI app code
Dockerfile                   builds the app image
docker-compose.yml           run on PC (local database container, builds image)
docker-compose.prod.yml      run on server (connects to RDS, pulls image from ECR)
requirements.txt             Python dependencies
.env.example                 example environment file
```
