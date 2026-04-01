# Use Python 3.14 slim image
FROM python:3.14-slim

# Set working directory
WORKDIR /app

# Copy requirements first for better caching
COPY requirements.txt .

# Install dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the application
COPY . .

# Set environment variables
ENV FLASK_APP=run.py
ENV FLASK_ENV=production
ENV SECRET_KEY=your-production-secret-key-change-this

# Create instance directory for SQLite database
RUN mkdir -p instance

# Run database migrations and seed data
RUN flask db upgrade
RUN python seed.py

# Expose port
EXPOSE 5000

# Run the application
CMD ["python", "run.py"]