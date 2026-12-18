FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# aiohttp sends a ready .gz copy to browsers that accept it (scenes: about 120 KB -> 25 KB)
RUN find bot/webapp/static -type f \( -name '*.js' -o -name '*.css' \) -exec gzip -9 -k -f {} +

# Start bot (migrations removed to avoid MissingGreenlet error)
CMD ["python", "-m", "bot.main"]
