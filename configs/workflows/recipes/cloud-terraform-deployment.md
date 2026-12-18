# Terraform deployment

**Trigger** Infrastructure, provider versions or IAM permissions change.

**On-demand skills** Run `agents-kit route "terraform IaC security rollout"`. Read one infrastructure guide and the relevant security controls.

## Execution

1. Confirm the account, region, workspace, backend lock and recovery owner. Inspect the module and `configs/workflows/templates/terraform-main.tf` via `read_file` (<= 80 lines). Keep credentials and state out of logs.
2. Pin providers and use `edit_file` for scoped module updates. Ask `codex-dispatch --role think` to check replacement risk, IAM expansion and service dependency order.
3. Run `terraform init`, `terraform fmt -check -recursive` and `terraform validate`. Save `terraform plan -out=tfplan.binary` in a protected workspace. Review with `terraform show tfplan.binary` locally. Treat plans as sensitive.
4. Require explicit approval for production or destructive actions. An authorized operator applies only the reviewed plan via `terraform apply tfplan.binary`. Stop on changed state and replan.

## Verification gate

Run health probes and `terraform plan -detailed-exitcode`. Exit 0 means no drift, 1 means error and 2 means pending changes. Investigate any nonzero result before proceeding.
