FROM pytorch/pytorch:2.13.0-cuda13.2-cudnn9-runtime

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV HF_HOME=/models/huggingface

WORKDIR /inference

COPY requirements.txt .

RUN python -m pip install \
    --no-cache-dir \
    --break-system-packages \
    -r requirements.txt

COPY app ./app

EXPOSE 8001

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8001"]