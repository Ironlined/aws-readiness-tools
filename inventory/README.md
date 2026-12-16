# Lightsail migration inventory

Get a private list of Magento Open Source, PrestaShop and Redmine version markers on a trusted, idle Bitnami copy. The tool returns a next step per detected installation. No AWS account, database connection or application execution is required.

From the inventory directory in [the repository](https://github.com/Ironlined/aws-readiness-tools/tree/main/inventory), use Python 3.11 or newer.

```sh
python3 ironlined_lightsail.py /path/to/bitnami
```

An installed wheel also supplies `ironlined-lightsail /path/to/app`. Point at a single application directory or a parent with magento, prestashop or redmine directories, optionally under each application's htdocs. Only recognized layouts are reported. Supply real directories on a copy, without symbolic links. Keep output private.

- Exit 0 means every detected version matches the tested source baseline. Review the remaining manual checks and run a migration rehearsal.
- Exit 1 means at least one detected version or Magento lock needs separate review. Never replace the lock to force a match.
- Exit 2 means the inspection could not finish or found no supported markers.

## How to use the result

| Source | What to check before a trial |
| --- | --- |
| Magento Open Source 2.4.8-p3 | Confirm the original Bitnami lock, local media, modules and checkout. [Other patches or custom dependencies](https://ironlined.dev/lightsail-magento-options.html) need a separate plan. Never downgrade to match the importer. |
| PrestaShop 9.1.1 | Check the [single-shop requirements](https://ironlined.dev/prestashop-checker.html). A different source version needs its own upgrade plan. |
| Redmine 6.0.9 | Check the [Lightsail export prerequisites](https://ironlined.dev/redmine-compatibility.html). |
| Redmine 6.1.6 | Review the [separate backup upgrade path](https://ironlined.dev/redmine-upgrade.html). The marker cannot prove you have a compatible backup and manifest. This still returns exit 1. |

The comparison reads version markers and the Magento lock where present. It cannot verify the database, media, extensions, installed patch history or actual recovery. Review the [Lightsail options](https://ironlined.dev/lightsail-migration.html) before choosing whether to move. An existing snapshot may suffice for a same-version replacement.
