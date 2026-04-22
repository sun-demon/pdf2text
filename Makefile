APP_NAME=pdf2text
CONTAINER_NAME=pdf2text
PORT=8000

build:
	docker build -t $(APP_NAME) .

run:
	docker run --name $(CONTAINER_NAME) -p $(PORT):$(PORT) $(APP_NAME)

up:
	docker-compose up --build

down:
	docker-compose down

clean:
	docker stop $$(docker ps -q) || true
	docker rm $$(docker ps -aq) || true
	docker rmi $(APP_NAME) || true

logs:
	docker logs -f $$(docker ps -q)
