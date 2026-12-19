# Deploy a Docker container locally

Use this guide to run the Nginx example on your own machine.

## Prerequisites

- Start Docker Desktop or the Docker Engine.
- Confirm that local port 8080 is free.

## Pull the image and start the container

1. Pull the image with `docker pull nginx:alpine`.
2. Start the container on a loopback port.

   ```sh
   docker run -d --name doc2do-nginx -p 127.0.0.1:8080:80 nginx:alpine
   ```

3. Run `docker ps --filter name=doc2do-nginx` and confirm that the container is running.

## Check the result

Open `http://127.0.0.1:8080` on the machine running Docker.

| Observation | Next action |
| --- | --- |
| The Nginx welcome page appears | The local deployment is ready. |
| The container exited | Run `docker logs doc2do-nginx` and review the output before retrying. |

## Clean up

When finished, run `docker stop doc2do-nginx` and `docker rm doc2do-nginx`.
