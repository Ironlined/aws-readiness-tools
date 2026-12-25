# AWS egress review for Terraform and OpenTofu plans

Check whether a planned AWS network has broad outbound rules, whether EC2 instances reference them and which gateway endpoints are visible. Estimate the processing charge you could avoid by moving eligible traffic off a zonal NAT gateway. Python 3.11+, standard library, [MIT](LICENSE). The analyzer runs locally without credentials or network access.

## Get the analyzer

Download the [source ZIP that includes OpenTofu support](https://github.com/Ironlined/aws-readiness-tools/archive/34317850d1070872dcf9a54418c03106449a645c.zip). Extract it and open a terminal in the extracted `aws-readiness-tools-34317850d1070872dcf9a54418c03106449a645c` folder. Run the commands below from that folder. With Python 3.11 or newer, you can run the analyzer directly. The v1.0.1 release downloads predate the analyzer.

## Check a saved plan

Run from the repository root in a trusted workspace. Use a Terraform or OpenTofu binary and providers you trust. JSON output can contain secrets. Keep the plan private and pipe it directly to Python. Never paste the plan into an issue, chat, CI log or website. [Terraform](https://developer.hashicorp.com/terraform/cli/commands/show) and [OpenTofu](https://opentofu.org/docs/cli/commands/show/) document this behavior.

```sh
terraform show -json /private/path/to/saved.plan | python3 guides/egress_plan.py
```

For an OpenTofu plan, run `tofu show -json` in place of `terraform show -json`.

On Windows use PowerShell 7.4 or newer with `python` in place of `python3`. The analyzer accepts up to 32 MiB of plan JSON with format version 1.x. It counts managed resources from `registry.terraform.io/hashicorp/aws` and `registry.opentofu.org/hashicorp/aws`. A state file or a text diff will fail. A successful run prints JSON even if it finds broad rules. It never applies a change.

## Reproduce a comparison

Use a fresh checkout of [the example](egress-example/main.tf) with no real account credentials. Initialization downloads the signed AWS provider. The example has fictional resource IDs and dummy credentials. Only plan it. Never run apply.

```sh
cd guides/egress-example
terraform init -backend=false
terraform plan -refresh=false -out=before.plan
terraform show -json before.plan | python3 ../egress_plan.py --gb 500 --eligible-gb 300
terraform plan -refresh=false -var=use_s3_endpoint=true -out=after.plan
terraform show -json after.plan | python3 ../egress_plan.py
```

Both plans show one zonal NAT and one all-protocol outbound rule. The NAT ID on the default route is still unknown. The second plan adds an S3 gateway endpoint. Check that the relevant route table and policies match before assuming any traffic moves.

The first scenario uses 730 hours, 500 total processed GB and 300 GB you independently verified could use a same-Region endpoint. At $0.045 per hour and per GB, NAT charges fall from $55.35 to $41.85. The potential $13.50 reduction leaves all hourly charges in place. Replace the [example AWS rates](https://aws.amazon.com/vpc/pricing/) with `--hourly` and `--per-gb`. Excludes public IPv4, cross-zone costs, other transfers, discounts, firewall waivers and taxes. Do not use that estimate for mixed rates or regional NAT. Omit cost flags if gateway mode is unresolved.

## Interpret the report

- `resource_ordinals` pairs a resource number with a finding. Count managed hashicorp/aws entries starting at 1 in planned_values.root_module, then visit child modules depth first in list order. Resource names, addresses, IDs and raw input stay out of the output.
- `broad_rules` includes IPv4 or IPv6 default destinations even on a single port. `all_protocol_rules` counts the subset with protocol -1. EC2 matches require a known group ID and a direct aws_instance attachment. Review [all attached groups](https://docs.aws.amazon.com/vpc/latest/userguide/security-group-rules.html), subnet routes, network ACLs and any filtering devices before drawing conclusions about connectivity.
- Check [S3 and DynamoDB gateway endpoints](https://docs.aws.amazon.com/vpc/latest/privatelink/gateway-endpoints.html) in each VPC. Counts span the plan. A gateway in another VPC gives no coverage. A plan can omit existing resources, deferred values and other workspaces. Zero findings cannot establish safety. The unresolved count flags selected unknowns only.
- Known default routes include inline and standalone routes to NAT or an internet gateway. The tool does not simulate packet paths, measure actual traffic, infer application destinations or prove a gateway is idle.

For configurable clients, consider an explicit proxy. For managed inspection compare AWS Network Firewall. For routed IPv4 HTTPS hostname filtering, compare the operating cost of an EC2 appliance. Ironlined sells one such appliance. [Compare approaches and prices](https://ironlined.dev/aws-network-firewall-vs-ec2.html).

Run the tests with `python3 -B -m unittest discover -s guides`. For issues provide a minimal fictional example. Follow [the security policy](../SECURITY.md) for private reports.
