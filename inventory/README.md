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

The comparison reads version markers and the Magento lock where present. It cannot verify the database, media, extensions, installed patch history or actual recovery. Review the [Lightsail options](https://ironlined.dev/lightsail-migration.html) before choosing whether to move. An existing snapshot may suffice for a same-version replacement.
