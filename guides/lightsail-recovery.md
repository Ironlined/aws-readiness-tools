# Rehearse a Lightsail recovery before deciding to move

On May 19, 2027, AWS plans to retire the Bitnami Magento, Redmine and PrestaShop blueprints from new launches. [AWS says](https://docs.aws.amazon.com/lightsail/latest/userguide/amazon-lightsail-faq-bitnami-blueprints.html) existing machines can keep running and snapshots can still launch replacements. A new host, a version upgrade and a recovery exercise are separate decisions.

## Start with the source

Use [the version comparison](https://ironlined.dev/lightsail-migration.html#version-path) or run the following on a trusted, idle local copy with Python 3.11 or later from the repository root.

```sh
python3 inventory/ironlined_lightsail.py /path/to/bitnami
```

Keep output private. A matching marker tells you which checklist to use. It cannot establish that customizations, permissions or payment history will survive. Keep the old installation available for rollback.

## Magento Open Source

Check the installed patch and original dependency lock separately. The constraint in composer.json can differ from the installed version. Run the check on a copy with local media.

```sh
python3 checks/store_check.py magento /path/to/magento
```

Ironlined tested the stock Bitnami 2.4.8-p3 source with its original lock. For a changed lock or another patch, preserve it and review dependencies before considering a move. Never downgrade to fit a checklist. For a rehearsal, use an isolated database with payment, email and fulfillment integrations disconnected. Record a SKU and stock level, reindex, find the SKU as a guest, place an offline order and reconcile stock, tax and order total. [Checkout worksheet](https://ironlined.dev/magento-checkout-test.html).

## PrestaShop

```sh
python3 checks/store_check.py prestashop /path/to/prestashop
```

Count modules and themes before the upgrade. On the same isolated test cart, compare the carrier list, shipping total, tax and stock in both stores. Include an address that normally changes the shipping rate. Ironlined tested the single-shop US English 9.1.1 path to 9.2.1. Another source needs its own upgrade rehearsal. [Module and shipping checks](https://ironlined.dev/prestashop-checker.html).

## Redmine

A matching issue count can hide a lost attachment or exposed private issue. Use two separate, trusted, idle Linux copies of the default files directory with no links, special files or nested mounts. Run unprivileged. Reading all bytes can take time. Never compare untrusted trees, live storage or mounted aliases.

```sh
python3 guides/compare_files.py /copy/source/files /copy/restored/files
```

This reads each regular file once and compares relative paths and SHA-256. It prints counts only. Exit 0 means file contents and paths match. Exit 1 reports differences. Exit 2 means the comparison is incomplete, including an empty tree. Empty directories, ownership and access controls are outside this check.

Open an attachment through Redmine as an authorized member. With a separate nonmember session, confirm that the restricted issue and its attachment stay private. Check a historical comment and role assignment. Repeat on a fresh restore. A file comparison alone cannot establish database consistency.

Ironlined tested the stock Lightsail 6.0.9 export. A 6.1.6 Ironlined backup with a compatible manifest is a [separate workflow](https://ironlined.dev/redmine-upgrade.html). For 6.0.13 and 6.1.7, rehearse separately. Do not relabel a backup.

### Compare a Redmine 6 installation with upstream files

[MIT license](LICENSE) · [Redmine upgrade paths](https://ironlined.dev/redmine-upgrade.html)

Run [redmine_source_check.py](redmine_source_check.py) on a trusted, idle copy of the application directory with Python 3.11 or newer. Use the release you actually found. Do not change a version marker to pass a check.

```sh
python3 guides/redmine_source_check.py /path/to/redmine 6.0.13
```

The script reads local Ruby files under `app/models` and `db/migrate` and reports only whether each group matches. Exit 0 means both match, 1 means differences and 2 means the comparison could not run. Inspect differences privately. Distribution patches, file names and line endings can all affect the result.

The reference digests come from [upstream Redmine](https://www.redmine.org/projects/redmine/wiki/Download) release archives for 6.0.9, 6.0.13 and 6.1.7. In each group, sort pairs of app-relative POSIX path and lowercase file SHA-256, encode as compact ASCII JSON arrays without spaces or a trailing newline, then compute SHA-256. All 317 migration files matched between 6.0.9 and 6.0.13. Nine model files differed, including membership, journal and project logic.

A match cannot verify database state, attachments, plugins or deployment security. Only stock 6.0.9 is on the tested Lightsail import path. For other versions keep your source and rehearse separately. [See the upgrade decision guide](https://ironlined.dev/redmine-upgrade.html).

## Decide whether to cut over

Write down the last recoverable transaction and the time to restore. If the replacement cannot reproduce the data, permissions or checkout, keep traffic on the original. If the new system already took writes, reconcile those writes before switching back.

Ironlined publishes paid EC2 images. These checks are free. If the goal is to recreate the current machine, a tested snapshot may be sufficient.
