# Use the official NVIDIA CUDA runtime as a parent image
FROM nvidia/cuda:12.1.1-runtime-ubuntu22.04

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE 1
ENV PYTHONUNBUFFERED 1
ENV HF_HOME="/app/huggingface"
ENV XDG_CACHE_HOME="/app/cache"

# Install a comprehensive list of system dependencies to support all ML libraries
RUN apt-get update && apt-get install -y --no-install-recommends \
    # Python essentials
    python3.10 \
    python3-pip \
    python3-dev \
    # Build tools for GPU libraries
    build-essential \
    gcc \
    g++ \
    # Standard utilities
    git \
    curl \
    wget \
    # For graphics and UI libraries required by OpenCV and others
    libgl1-mesa-glx \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libgomp1 \
    # For video processing
    libgstreamer1.0-0 \
    libgstreamer-plugins-base1.0-0 \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*

# Set python3.10 as the default python
RUN ln -s /usr/bin/python3.10 /usr/bin/python

# Create and set the working directory
WORKDIR /app

# Copy the entire application source code into the container
COPY . /app/

# Install Python dependencies from requirements.txt located in the app directory
RUN pip install --no-cache-dir -r requirements.txt

# Expose the port the app runs on
EXPOSE 8000

# The CMD is specified in the docker-compose.yml file to ensure consistency. 