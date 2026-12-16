# A two-host test for outbound HTTPS on AWS

A build worker needs one package host. Another hostname should stay unavailable. Can a simple allowlist do that job? Start by testing the rule independently of DNS, VPC routing and the client. Then test a fresh connection on a private subnet. A working rule and a working network answer different questions.

## Decide whether a gateway fits

If the worker only needs supported AWS services, price [VPC endpoints](https://docs.aws.amazon.com/vpc/latest/privatelink/what-is-privatelink.html) first. For managed inspection or multiple protocols, consider [AWS Network Firewall](https://aws.amazon.com/network-firewall/). If you need to allow one URL path while blocking another on the same host, a hostname rule cannot do it.

For private IPv4 clients using TCP 443 with a visible TLS server name, a self-managed gateway may fit. Include staff time for upgrades and recovery. The [free assessment](https://ironlined.dev/aws-egress-assessment.html) compares one or two zones and generates a Terraform file locally. One gateway per zone alone does not deliver automatic failover.

## Predict a decision locally

With Node.js 20 or later, run this from the root of this repository. No credentials or network lookup are involved.

```sh
node -e "const parse=require('./web/allowlist.js'); for(const h of ['api.example.org','cdn.example.org']) console.log(h,parse('10.20.10.0/24','api.example.org',h).match)"
```

Expect `true` for the API and `false` for the CDN. These are illustrative names. A package service might redirect to a separate download hostname. Check every required hostname before enforcing a rule.

## Make Terraform prove what it will change

In the assessment, choose exact hostnames. Try two zones and inspect the proposed subnets. Save the downloaded `main.tf` in a new, empty private directory. Use Terraform 1.6 or newer with Git available.

```sh
terraform init
terraform validate
terraform plan
```

Initialization downloads the [policy module](https://registry.terraform.io/modules/Ironlined/https-egress/aws/1.0.0). Expect the output named `policy_json`, two disjoint workload ranges, the same hosts for both and mode `observe`. There should be no managed resource changes. Keep the plan private. Stop if your directory contains other infrastructure.

[Test a redirect in Terraform](https://ironlined.dev/terraform-https-allowlist.html) or [compare one and two zones](https://ironlined.dev/aws-network-firewall-vs-ec2.html) before running a paid test.

## Prove enforcement separately

Ironlined sells an AWS Marketplace gateway. Our [optional isolated evaluation](https://ironlined.dev/gateway-quickstart.html#launch) uses its own fixed policy, a new VPC, a gateway and a test client. AWS charges apply even during a software trial. It does not import your local Terraform file.

| Fresh connection to | Observe | Enforce |
| --- | --- | --- |
| checkip.amazonaws.com | Allowed | Allowed |
| awscli.amazonaws.com | Allowed with a mismatch | Denied |

Inspect stack outputs and the gateway decision. If both hosts fail, check connectivity before blaming the rule. An error from the remote website does not prove a block. Delete the evaluation stack and check that resources are gone. Production changes need independent rollback and failover tests.
