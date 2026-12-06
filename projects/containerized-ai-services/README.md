# Containerized AI Services

New portfolio implementation. Deploys the [inference API](../llm-inference-server) as two replicas behind a Kubernetes ClusterIP service. The image and example manifest run the API in demo mode. Each replica has its own request queue and cache.

With Docker, kubectl and a local kind cluster installed, run from this directory:

```sh
docker build -t portfolio-inference:local ../llm-inference-server
kind load docker-image portfolio-inference:local
kubectl create secret generic inference-auth --from-literal=token=local-demo-token
kubectl apply -f k8s.yaml
kubectl rollout status deployment/inference
kubectl port-forward service/inference 8000:8000
```

In a second terminal, request `http://localhost:8000/health`. Use `kubectl get pods -l app=inference` for health, `kubectl logs -l app=inference` for application logs and `kubectl top pods -l app=inference` for resource usage when Metrics Server is installed. Review replica and memory settings before packaging a real model.

Remove the demo with `kubectl delete -f k8s.yaml` and `kubectl delete secret inference-auth`.
