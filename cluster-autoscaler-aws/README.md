# cluster-autoscaler-aws

Starts an EC2 node when an opted-in pod does not fit at home, and terminates it after the node is idle.
AWS infrastructure is in [terraform/k3s-burst-aws](https://github.com/kai-wei-mo/terraform/tree/main/k3s-burst-aws).

## Opt a workload in

Home nodes first, EC2 only when they are full:

```yaml
tolerations:
  - key: chaewon.io/capacity-type
    operator: Equal
    value: ec2
    effect: NoSchedule
```

Always on EC2: also add

```yaml
nodeSelector:
  chaewon.io/capacity-type: ec2
```

- Set resource requests. "Full" is decided by requests, not real usage.
- One pod can request at most about 1.8 CPU and 7 GiB.
- Do not opt in anything with a `local-path` or `hostPath` volume. That data is deleted with the node.
- A pod that keeps running keeps its node running, at about $2.50 a day.

## Seal the AWS key

After `terraform apply` in `terraform/k3s-burst-aws`, from this directory:

```bash
kubectl create secret generic cluster-autoscaler-aws -n cluster-autoscaler-aws \
  --from-literal=access-key-id="$(terraform -chdir=../../terraform/k3s-burst-aws output -raw access_key_id)" \
  --from-literal=secret-access-key="$(terraform -chdir=../../terraform/k3s-burst-aws output -raw secret_access_key)" \
  --dry-run=client -o yaml | kubeseal --format yaml > sealed-cluster-autoscaler-aws.yaml
```

## Regenerate `install.yaml`

```bash
./scripts/render-helm.sh cluster-autoscaler-aws
```
