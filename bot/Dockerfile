FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir "aiogram==3.*" gspread
COPY bot.py .
CMD ["python", "bot.py"]
