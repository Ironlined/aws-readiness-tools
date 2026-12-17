# AWS readiness tools by Ironlined

Run local checks before moving a Bitnami Lightsail installation, recovering Metabase or changing an EC2 outbound policy. No AWS sign-in or API keys required. [Start with a guided check in your browser](https://ironlined.dev/tools.html).

## Practical walkthroughs

The Python utilities and walkthroughs in this section are available under the [MIT license](guides/LICENSE).

- [Analyze a Terraform plan for NAT charges, gateway endpoints and broad outbound rules](guides/egress-plan.md). Includes a plan-only AWS example.
- [Check an HTTPS allowlist locally and preview it with Terraform](guides/https-egress.md). [Try the AWS egress assessment](https://ironlined.dev/aws-egress-assessment.html).
- [Rehearse a Lightsail recovery for Magento, PrestaShop or Redmine](guides/lightsail-recovery.md). Compare the files on two copies without printing customer filenames.
- [Test a Metabase dashboard after a restore](guides/metabase-restore.md). Check both results and restricted access.

[Compare local Redmine 6 files with upstream](guides/lightsail-recovery.md#compare-a-redmine-6-installation-with-upstream-files) before choosing a recovery path. The check runs offline and reports differences by group.

## Identify a Lightsail installation

Use the [offline inventory](inventory/README.md) on a trusted, idle copy to identify supported Magento, PrestaShop and Redmine version markers, compare the original Magento lock and get the next manual checks. Requires Python 3.11 or newer.

Install [ironlined-lightsail from PyPI](https://pypi.org/project/ironlined-lightsail/) in a virtual environment, then replace the example path with your local copy.

```sh
python -m pip install ironlined-lightsail==1.0.0
ironlined-lightsail /path/to/bitnami
```

To run from a checkout without installing anything, use `python3 inventory/ironlined_lightsail.py /path/to/bitnami`. A version match still requires manual checks before migration.

## Choose your check

| Goal | Tool | What still needs a rehearsal |
| --- | --- | --- |
| Redmine 6.0.9 to 7.0.4 | [Redmine source, runtime and attachment checks](redmine/README.md) | Project access, attachments and application behavior |
| Magento Open Source 2.4.8-p3 to 2.4.9 | [Store file checks](checks/README.md) | Payment history, removed features, checkout and indexing |
| PrestaShop 9.1.1 to 9.2.1 | [Theme, module and image inventory](checks/README.md) | Carrier, language, invoice and module compatibility |
| Metabase application recovery | [Backup status and age check](checks/README.md) | Retrieve the exact S3 version, restore and test viewer access |
| VPC HTTPS egress | [Observe-only policy builder](https://ironlined.dev/https-allowlist.html) | Check actual routes, TLS hostnames and decision logs |

The file tools are designed for trusted, idle local copies. Read their documentation before running them. Never paste application secrets, database exports, customer data or recovery keys into issues.

## Quick test

Use Python 3.11 or newer on Linux and Node.js 20 or newer. No dependency installation is needed.

```sh
python3 -m unittest discover -s checks
python3 -m unittest discover -s redmine
node web/test-policy.js
node web/test-readiness.js
```

Try a local policy preview using sample hostnames. It writes JSON to standard output and makes no network requests.

```sh
node -e "const build=require('./web/allowlist.js'); console.log(build('10.20.10.0/24','docs.aws.amazon.com','awscli.amazonaws.com').json)"
```

The web modules expose the rule logic used on [Ironlined](https://ironlined.dev/). The generated policy uses observe mode. The preview cannot establish that traffic follows the intended route.

## Field guides

- [Do you need to leave Lightsail?](https://ironlined.dev/lightsail-migration.html)
- [Compare operating costs](https://ironlined.dev/migration-costs.html)
- [Plan a cutover and rollback](https://ironlined.dev/migration-rehearsal.html)
- [Recover an earlier dashboard](https://ironlined.dev/restore-drill.html)

Ironlined publishes paid AWS Marketplace images. These utilities are free to run for personal and business assessments. They do not guarantee compatibility or require a purchase. Copyright 2026 Ironlined LLC. All other rights reserved.

## Contact Ironlined

- For setup, compatibility or recovery help, email [support@ironlined.dev](mailto:support@ironlined.dev).
- Report suspected vulnerabilities privately to [security@ironlined.dev](mailto:security@ironlined.dev). See our [security policy](SECURITY.md).
- [Ask for a free deployment assessment](https://ironlined.dev/evaluation.html) or email [sales@ironlined.dev](mailto:sales@ironlined.dev).
- For other questions, email [contact@ironlined.dev](mailto:contact@ironlined.dev).
