from setuptools import setup, find_packages

setup(
    name="whisperprobe",
    version="0.1.0",
    description="Self-hosted network diagnostic probe with REST API and WebSocket stream",
    author="Aman Sachan",
    author_email="amansachan92905@gmail.com",
    url="https://github.com/AmSach/WhisperProbe",
    packages=find_packages(),
    install_requires=[
        "fastapi>=0.115.0",
        "uvicorn[standard]>=0.30.0",
        "httpx>=0.27.0",
        "speedtest-cli>=2.1.3",
    ],
    entry_points={
        "console_scripts": [
            "whisperprobe=core.server:main",
        ],
    },
    python_requires=">=3.10",
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: System Administrators",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: System :: Networking :: Monitoring",
    ],
)