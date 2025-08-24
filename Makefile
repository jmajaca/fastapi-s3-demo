build:
	docker build -t fastapi-s3-app:latest .

k8s-prepare:
	helm repo add ingress-nginx https://kubernetes.github.io/ingress-nginx
	helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
	helm repo update
	helm install ingress-nginx ingress-nginx/ingress-nginx --namespace ingress-nginx --create-namespace
	helm install prometheus-operator prometheus-community/kube-prometheus-stack --namespace monitoring --create-namespace
	helm install loki grafana/loki-stack --set promtail.enabled=true --namespace monitoring
	kubectl create namespace staging
	kubectl create namespace production

aws-whitelist:
	curl -s https://ip-ranges.amazonaws.com/ip-ranges.json | jq -r '.prefixes[] | select(.service=="S3" and .region=="eu-west-1") | .ip_prefix'

up:
	docker compose up --build

apply-staging:
	cd terraform && terraform workspace select staging && terraform apply -var-file="staging.tfvars"

apply-production:
	cd terraform && terraform workspace select production && terraform apply -var-file="production.tfvars"

deploy-staging:
	helm upgrade --install fastapi-s3-app kubernetes/fastapi-s3-app --namespace staging --values kubernetes/fastapi-s3-app/values.staging.yaml --set config.secrets.AWS_ACCESS_KEY_ID=$$AWS_ACCESS_KEY_ID --set config.secrets.AWS_SECRET_ACCESS_KEY=$$AWS_SECRET_ACCESS_KEY --set config.secrets.AWS_DEFAULT_REGION=eu-west-1

deploy-production:
	helm upgrade --install fastapi-s3-app kubernetes/fastapi-s3-app --namespace production --values kubernetes/fastapi-s3-app/values.production.yaml --set config.secrets.AWS_ACCESS_KEY_ID=$$AWS_ACCESS_KEY_ID --set config.secrets.AWS_SECRET_ACCESS_KEY=$$AWS_SECRET_ACCESS_KEY --set config.secrets.AWS_DEFAULT_REGION=eu-west-1
