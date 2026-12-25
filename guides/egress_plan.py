"""Read Terraform and OpenTofu JSON plans locally without provider calls."""
import argparse
import json
import sys
from collections import Counter
from decimal import Decimal, ROUND_HALF_UP

LIMIT = 32 * 1024 * 1024
AWS = "registry.terraform.io/hashicorp/aws"
AWS_PROVIDERS = (AWS, "registry.opentofu.org/hashicorp/aws")


def resources(root):
    stack = [root]
    while stack:
        module = stack.pop()
        for entry in module.get("resources", []):
            if entry["mode"] == "managed" and entry["provider_name"] in AWS_PROVIDERS:
                yield entry
        stack.extend(reversed(module.get("child_modules", [])))


def rules(entry):
    kind, v = entry["type"], entry["values"]
    if kind in ("aws_security_group", "aws_default_security_group"):
        yield from v.get("egress") or []
    elif kind == "aws_vpc_security_group_egress_rule" or (
            kind == "aws_security_group_rule" and v.get("type") == "egress"):
        yield v


def public_dest(rule):
    return ("0.0.0.0/0" in (rule.get("cidr_blocks") or []) or
            "::/0" in (rule.get("ipv6_cidr_blocks") or []) or
            rule.get("cidr_ipv4") == "0.0.0.0/0" or rule.get("cidr_ipv6") == "::/0")


def estimate(count, gb, eligible, hourly, per_gb):
    if not all(x.is_finite() and 0 <= x <= 10**9 for x in (gb, eligible, hourly, per_gb)) or eligible > gb:
        raise ValueError
    def usd(x):
        return str(x.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
    return {"nat_730h_usd": usd(count * 730 * hourly + gb * per_gb),
            "remaining_usd": usd(count * 730 * hourly + (gb - eligible) * per_gb),
            "potential_processing_reduction_usd": usd(eligible * per_gb)}


def analyze(plan, gb=None, eligible=Decimal(0), hourly=Decimal("0.045"), per_gb=Decimal("0.045")):
    if (not plan["format_version"].startswith("1.") or plan.get("errored") or
            not isinstance(plan.get("resource_changes", []), list)):
        raise ValueError
    entries = list(resources(plan["planned_values"]["root_module"]))
    unknown = {r["address"]: r["change"].get("after_unknown", {})
               for r in plan.get("resource_changes", []) if r.get("mode") == "managed"}
    counts = Counter(zonal_nat=0, other_nat=0, s3_gateway=0, dynamodb_gateway=0,
                     default_nat_routes=0, default_internet_routes=0, broad_rules=0,
                     all_protocol_rules=0, ec2_with_all_protocol_rule=0, unresolved=0)
    exposed_groups = set()
    evidence = []
    for n, entry in enumerate(entries, 1):
        kind, v = entry["type"], entry["values"]
        pending = unknown.get(entry["address"], {})
        def flag(metric):
            counts[metric] += 1
            evidence.append([n, metric])
        if kind == "aws_nat_gateway":
            if pending.get("availability_mode") or not (v.get("availability_mode") == "zonal" or
                    ("availability_mode" not in v and v.get("subnet_id"))):
                flag("other_nat")
            else:
                flag("zonal_nat")
        if kind == "aws_vpc_endpoint":
            service = (v.get("service_name") or "").split(".")[-1]
            if not service or not v.get("vpc_endpoint_type"):
                flag("unresolved")
            elif v["vpc_endpoint_type"] == "Gateway" and service in ("s3", "dynamodb"):
                flag(service + "_gateway")
        if kind in ("aws_route", "aws_route_table", "aws_default_route_table"):
            routes = [v] if kind == "aws_route" else v.get("route") or []
            if pending.get("route"):
                flag("unresolved")
            for route in routes:
                if (route.get("destination_cidr_block") or route.get("cidr_block")) != "0.0.0.0/0" and (
                        route.get("destination_ipv6_cidr_block") or route.get("ipv6_cidr_block")) != "::/0":
                    continue
                if route.get("nat_gateway_id"):
                    flag("default_nat_routes")
                elif (route.get("gateway_id") or "").startswith("igw-"):
                    flag("default_internet_routes")
                elif kind == "aws_route" and (pending.get("nat_gateway_id") or pending.get("gateway_id")):
                    flag("unresolved")
        if kind in ("aws_security_group", "aws_default_security_group", "aws_security_group_rule",
                    "aws_vpc_security_group_egress_rule") and any(pending.get(k) for k in
                    ("egress", "cidr_ipv4", "cidr_ipv6", "cidr_blocks", "ipv6_cidr_blocks", "ip_protocol", "protocol")):
            flag("unresolved")
        for rule in rules(entry):
            if not public_dest(rule):
                continue
            flag("broad_rules")
            if str(rule.get("ip_protocol", rule.get("protocol"))) == "-1":
                flag("all_protocol_rules")
                group = v.get("security_group_id") or (v.get("id") if kind.endswith("_group") else None)
                if group:
                    exposed_groups.add(group)
    for n, entry in enumerate(entries, 1):
        if entry["type"] == "aws_instance":
            ids = entry["values"].get("vpc_security_group_ids")
            if ids and exposed_groups.intersection(ids):
                counts["ec2_with_all_protocol_rule"] += 1
                evidence.append([n, "ec2_with_all_protocol_rule"])
            elif not ids:
                counts["unresolved"] += 1
    notes = []
    if not entries:
        notes.append("No managed hashicorp/aws resources were visible. Check the workspace and plan scope.")
    if not plan.get("complete", True) or counts["unresolved"]:
        notes.append("Some planned values are unresolved or deferred. Verify final targets, group IDs and attachments.")
    if counts["other_nat"]:
        notes.append("Regional or unresolved NAT entries need per-zone billing data. Omit --gb to inspect this plan without pricing.")
    if counts["zonal_nat"]:
        for service in ("s3", "dynamodb"):
            if counts[service + "_gateway"]:
                notes.append(service + " gateway present. Check its VPC, route table associations, policies and Region.")
            else:
                notes.append("No " + service + " gateway visible. Check same-Region NAT bytes and existing endpoints outside this plan.")
    if counts["broad_rules"]:
        notes.append("Review unrestricted destinations and required ports across all attached groups. A rule alone cannot establish internet access.")
    notes.append("Use AWS gateway endpoints for eligible S3 or DynamoDB traffic. Keep NAT for general outbound translation.")
    notes.append("For filtering, compare an explicit proxy for configurable clients, a routed gateway for IPv4 HTTPS hostnames, or AWS Network Firewall for managed inspection.")
    if not all(x.is_finite() and 0 <= x <= 10**9 for x in (eligible, hourly, per_gb)):
        raise ValueError
    if gb is None and eligible:
        raise ValueError
    costs = None
    if gb is not None:
        if not counts["zonal_nat"] or counts["other_nat"]:
            raise ValueError
        costs = estimate(counts["zonal_nat"], gb, eligible, hourly, per_gb)
        notes.append("Scenario only. Includes zonal NAT hours and processing before discounts or waivers. Verify billable GB, routing and other charges.")
    return {"managed_aws_resources": len(entries), "counts": dict(counts),
            "resource_ordinals": evidence, "scenario": costs, "review": notes}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gb", help="Monthly billable GB through the planned zonal NAT gateways combined")
    parser.add_argument("--eligible-gb", default="0", help="Of those GB, amount that can move to gateway endpoints")
    parser.add_argument("--hourly", default="0.045", help="USD per zonal NAT hour")
    parser.add_argument("--per-gb", default="0.045", help="USD per processed GB")
    args = parser.parse_args()
    try:
        raw = sys.stdin.buffer.read(LIMIT + 1)
        if len(raw) > LIMIT:
            raise ValueError
        report = analyze(json.loads(raw), Decimal(args.gb) if args.gb is not None else None,
                         Decimal(args.eligible_gb), Decimal(args.hourly), Decimal(args.per_gb))
    except (ValueError, KeyError, TypeError, ArithmeticError, AttributeError, RecursionError, OSError):
        sys.exit("Use a valid Terraform 1.x JSON plan up to 32 MiB. For costs use only known zonal NAT gateways and check rates and eligible GB.")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
