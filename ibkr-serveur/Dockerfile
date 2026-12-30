FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir "alpaca-py>=0.35.0,<1" "ib_async==3.1.0" "pandas>=2.2,<4" "numpy>=1.26,<3" python-dotenv requests tzdata
COPY *.py ./
ENV PYTHONUNBUFFERED=1 COURTIER=ibkr IBKR_JOURNAL=/app/etat
CMD ["python", "serveur.py"]
