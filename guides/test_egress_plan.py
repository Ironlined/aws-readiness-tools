import json
from decimal import Decimal
from pathlib import Path
import subprocess
import sys
import unittest

from egress_plan import AWS, analyze


def row(kind, **values):
    return dict(mode="managed", address="private-name-" + kind, type="aws_" + kind,
                provider_name=AWS, values=values)


def plan(*rows):
    return dict(format_version="1.2", planned_values=dict(root_module=dict(
        child_modules=[dict(resources=list(rows))])))


class EgressTests(unittest.TestCase):
    def test_costs(self):
        p = plan(row("nat_gateway", availability_mode="zonal"), row("nat_gateway", subnet_id="subnet-1"))
        self.assertEqual(analyze(p, Decimal(500), Decimal(300))["scenario"], dict(
            nat_730h_usd="88.20", remaining_usd="74.70", potential_processing_reduction_usd="13.50"))
        for value in ("NaN", "-1", "501", "Infinity"):
            with self.assertRaises(ValueError):
                analyze(p, Decimal(500), Decimal(value))

    def test_unknown_nat(self):
        p = plan(row("nat_gateway", subnet_id="subnet-1"), row("nat_gateway", availability_mode="regional"))
        p["resource_changes"] = [dict(mode="managed", address="private-name-nat_gateway",
                                      change=dict(after_unknown=dict(availability_mode=True)))]
        self.assertEqual(analyze(p)["counts"]["other_nat"], 2)
        with self.assertRaises(ValueError):
            analyze(p, Decimal(50))

    def test_scopes(self):
        p = plan(row("security_group", id="sg-a", egress=[dict(protocol="-1", cidr_blocks=["0.0.0.0/0"])]),
                 row("security_group_rule", type="ingress", protocol="-1", cidr_blocks=["0.0.0.0/0"]),
                 row("vpc_security_group_egress_rule", ip_protocol="tcp", cidr_ipv6="::/0"),
                 row("security_group_rule", type="egress", protocol="-1", ipv6_cidr_blocks=["::/0"]),
                 row("instance", vpc_security_group_ids=["sg-a"]), row("instance", vpc_security_group_ids=["sg-b"]))
        c = analyze(p)["counts"]
        self.assertEqual((c["broad_rules"], c["all_protocol_rules"], c["ec2_with_all_protocol_rule"]), (3, 2, 1))
        self.assertNotIn("private-name", json.dumps(analyze(p)))

    def test_aws_provider_addresses(self):
        rule = row("vpc_security_group_egress_rule", ip_protocol="-1", cidr_ipv4="0.0.0.0/0")
        opentofu = dict(rule, provider_name="registry.opentofu.org/hashicorp/aws")
        other_registry = dict(rule, provider_name="registry.example.org/hashicorp/aws")
        other_namespace = dict(rule, provider_name="registry.opentofu.org/example/aws")

        expected = analyze(plan(rule))
        self.assertEqual(expected["counts"]["all_protocol_rules"], 1)
        self.assertEqual(analyze(plan(opentofu, other_registry, other_namespace,
                                      dict(opentofu, mode="data"))), expected)

    def test_routes(self):
        p = plan(row("route", nat_gateway_id="nat-a", destination_cidr_block="0.0.0.0/0"),
                 row("route_table", route=[dict(gateway_id="igw-test", ipv6_cidr_block="::/0")]),
                 row("vpc_endpoint", service_name="com.amazonaws.us-east-1.s3", vpc_endpoint_type="Interface"),
                 row("vpc_endpoint", service_name="com.amazonaws.us-east-1.dynamodb", vpc_endpoint_type="Gateway"),
                 dict(row("nat_gateway", subnet_id="a"), mode="data"))
        c = analyze(p)["counts"]
        self.assertEqual([c[k] for k in ("default_nat_routes", "default_internet_routes",
                                         "s3_gateway", "dynamodb_gateway", "zonal_nat")], [1, 1, 0, 1, 0])

    def test_fail_closed(self):
        for raw in ("private-name", "{}", '{"format_version":"1.2","values":{}}',
                    json.dumps(dict(plan(), format_version="2.0")), json.dumps(dict(plan(), errored=True))):
            run = subprocess.run([sys.executable, str(Path(__file__).with_name("egress_plan.py"))],
                                 input=raw, text=True, capture_output=True)
            self.assertNotEqual(run.returncode, 0)
            self.assertNotIn("private-name", run.stderr)
            self.assertFalse(run.stdout)
