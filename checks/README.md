# Ironlined readiness tools

These local checks help plan a private rehearsal. They do not connect to AWS, contact a database or modify an application. Use a trusted, idle Linux copy with conventional local filesystems and Python 3.11 or later. Review the code first. Run without elevated privileges. Do not use a live writable store, remote storage, nested mounts or untrusted directory trees. Scanning large media collections can take time.

## Magento or PrestaShop

Replace the final argument with the root of your copy. The Magento root contains composer.lock and pub/media. The PrestaShop root contains img, themes and modules.

```sh
python3 store_check.py magento /path/to/magento
python3 store_check.py prestashop /path/to/prestashop
```

The Magento check compares the Bitnami 2.4.8-p3 dependency lock and installed package version. The PrestaShop check counts module and theme directories. Media byte totals exclude unreadable, linked and special entries. A total does not include database size, indexes, backups or space for temporary copies. A file scan cannot verify application data, enabled features, credentials, missing references or plugin behavior.

## Ironlined Metabase

Use a protected local copy of /var/lib/ironlined-metabase/control/backup-status.json. Do not copy recovery keys or archive contents into this directory. Choose your own maximum age in hours.

```sh
python3 backup_check.py /path/to/backup-status.json --max-hours 24
```

A successful receipt records an upload at a point in time. It cannot establish whether a backup still exists, whether the key works or whether dashboard permissions are correct. Test recovery on an isolated host.

Exit 0 means the file checks completed without flagged issues. Exit 1 means review is required. Exit 2 means inspection was incomplete or arguments were invalid. Run python3 -m unittest discover for offline tests. Use the [guided assessments](https://ironlined.dev/tools.html) for the remaining manual checks.

Copyright 2026 Ironlined LLC. You may run these utilities free of charge for your own personal or business assessments. Ironlined retains ownership. No warranty or migration guarantee is provided.
