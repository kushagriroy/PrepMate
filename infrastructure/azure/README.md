# Azure Cloud Deployment Guide (ACR, AKS, PostgreSQL, Blob Storage, Monitor)

> **Note**: These instructions and manifests are deployment-ready templates. Local development remains completely independent of Azure credentials.

## 1. Provision Azure Resources

```bash
RESOURCE_GROUP="rg-interview-copilot"
LOCATION="eastus"
ACR_NAME="acrinterviewcopilot"
AKS_NAME="aks-interview-copilot"
PG_SERVER="pg-interview-copilot"
STORAGE_ACCOUNT="stinterviewcopilot"

az group create --name $RESOURCE_GROUP --location $LOCATION

# 1. Azure Container Registry (ACR)
az acr create --resource-group $RESOURCE_GROUP --name $ACR_NAME --sku Basic

# 2. Azure Database for PostgreSQL Flexible Server
az postgres flexible-server create \
  --resource-group $RESOURCE_GROUP \
  --name $PG_SERVER \
  --location $LOCATION \
  --admin-user interview_admin \
  --admin-password "<STRONG_PASSWORD>" \
  --sku-name Standard_B2s \
  --tier Burstable \
  --version 16

az postgres flexible-server db create \
  --resource-group $RESOURCE_GROUP \
  --server-name $PG_SERVER \
  --database-name interview_copilot

# 3. Azure Blob Storage (Audio & PDF Reports)
az storage account create \
  --name $STORAGE_ACCOUNT \
  --resource-group $RESOURCE_GROUP \
  --location $LOCATION \
  --sku Standard_LRS

az storage container create --name interview-audio --account-name $STORAGE_ACCOUNT
az storage container create --name interview-reports --account-name $STORAGE_ACCOUNT

# 4. Azure Kubernetes Service (AKS) attached to ACR
az aks create \
  --resource-group $RESOURCE_GROUP \
  --name $AKS_NAME \
  --node-count 2 \
  --node-vm-size Standard_D4s_v3 \
  --attach-acr $ACR_NAME \
  --enable-managed-identity \
  --generate-ssh-keys

az aks get-credentials --resource-group $RESOURCE_GROUP --name $AKS_NAME
```

## 2. Build & Push Container Images to ACR

```bash
az acr login --name $ACR_NAME

docker build -t $ACR_NAME.azurecr.io/interview-backend:latest ./backend
docker build -f ./backend/Dockerfile.worker -t $ACR_NAME.azurecr.io/interview-ml-worker:latest ./backend
docker build --build-arg VITE_API_BASE_URL=/api/v1 -t $ACR_NAME.azurecr.io/interview-frontend:latest ./frontend

docker push $ACR_NAME.azurecr.io/interview-backend:latest
docker push $ACR_NAME.azurecr.io/interview-ml-worker:latest
docker push $ACR_NAME.azurecr.io/interview-frontend:latest
```

## 3. Deploy to AKS

1. Copy `infrastructure/kubernetes/secrets.yaml.example` to `secrets.yaml` and fill in your Azure PostgreSQL connection string, Redis URL, Kafka bootstrap servers, Azure Storage connection string, JWT secret, and optional LLM / Application Insights keys.
2. Replace `<ACR_NAME>` in `backend-deployment.yaml`, `worker-deployment.yaml`, and `frontend-deployment.yaml`.
3. Apply manifests:

```bash
kubectl apply -f infrastructure/kubernetes/namespace.yaml
kubectl apply -f infrastructure/kubernetes/configmap.yaml
kubectl apply -f infrastructure/kubernetes/secrets.yaml
kubectl apply -f infrastructure/kubernetes/backend-deployment.yaml
kubectl apply -f infrastructure/kubernetes/worker-deployment.yaml
kubectl apply -f infrastructure/kubernetes/frontend-deployment.yaml
kubectl apply -f infrastructure/kubernetes/services.yaml
kubectl apply -f infrastructure/kubernetes/hpa.yaml
kubectl apply -f infrastructure/kubernetes/ingress.yaml
```

## 4. Azure Monitor / Application Insights

Set `APPLICATIONINSIGHTS_CONNECTION_STRING` in `secrets.yaml` and enable AKS Container Insights:

```bash
az aks enable-addons --resource-group $RESOURCE_GROUP --name $AKS_NAME --addons monitoring
```
