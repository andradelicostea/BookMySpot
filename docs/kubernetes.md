# Deployment și operare Kubernetes / Helm

## Resurse create de chart
- `Deployment` frontend (2 replici, Nginx non-root UID 101)
- `Deployment` backend (2–5 replici via HPA, Flask non-root UID 10001)
- `StatefulSet` MongoDB (1 replică + `volumeClaimTemplates` PVC 1Gi)
- `Service` frontend (NodePort 30080), backend (ClusterIP 5000), mongodb (ClusterIP 27017)
- `ConfigMap` și `Secret`
- `HorizontalPodAutoscaler` (CPU țintă 60%)
- `ServiceMonitor`, `PrometheusRule`, `ConfigMap` dashboard Grafana
- `Ingress` (opțional, activabil în `values-production.yaml`)

## Testarea persistenței datelor
1. Creează o rezervare din interfața web.
2. Șterge Pod-ul MongoDB: `kubectl delete pod bookmyspot-mongodb-0 -n bookmyspot`.
3. Așteaptă recrearea automată: `kubectl get pods -n bookmyspot -w`.
4. Reîncarcă pagina „Rezervările mele” — rezervarea este intactă deoarece PVC-ul a fost reatașat.
