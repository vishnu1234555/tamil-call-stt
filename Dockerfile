# Python and the packages only. The code, the recordings and the API key stay in the project folder.
FROM python:3.12-slim
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
# The kili model (2.4 GB) is saved in /models
ENV HF_HOME=/models
WORKDIR /app
ENTRYPOINT ["python"]
