FROM lab6-lakehouse:1
RUN pip install --no-cache-dir confluent-kafka==2.8.2
WORKDIR /stream
COPY src/ .
ENV PYTHONUNBUFFERED=1
ENTRYPOINT ["python"]
