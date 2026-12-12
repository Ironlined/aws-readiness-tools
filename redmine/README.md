# Ironlined Redmine migration checker 1.1

Check a stock Bitnami Lightsail Redmine 6.0.9 source before rehearsing a move to Ironlined Redmine 7.0.4. Free to use for personal or business assessments. No signup or AWS credentials. This is an independent Ironlined tool. It does not run an export, stop services or guarantee migration.

## Run locally

Extract the ZIP. Review the code. From this directory use Python 3.8 or newer without elevated privileges.

```sh
python3 redmine_check.py
python3 redmine_check.py --root /opt/bitnami/redmine
python3 redmine_check.py --questions
python3 redmine_check.py --answers answers.json --json
python3 -m unittest -v test_checker
```

The checker requires Python 3.8+. The current export helper requires Python 3.11+ with hashlib.file_digest. Before stopping writes run /usr/bin/python3 redmine_check.py --root /opt/bitnami/redmine on the source. Only this standard path triggers automatic prerequisite checks. Verify the same interpreter and executables will be used under the export account. The probe checks file availability, not Rails readiness, available space or database access.

The first two commands are interactive. With --root use only a trusted local Redmine installation. The scan reads the version constants and checks directories for plugins and local files. It never loads Rails, connects to a database or transmits results. It cannot verify a blueprint or loaded plugins from file names. Confirm the version in Administration even when the scan reports 6.0.9. Unreadable files can limit detection. Choose unsure when evidence is missing.

Optionally add `--scan-files` with `--root` on a trusted local Linux copy. The scan walks the files directory and counts ordinary, unsupported and inaccessible entries. It reads metadata only. Large collections can take time. Avoid remote mounts and directories being modified. A clean scan cannot detect missing database references. The exporter still needs to validate the complete attachment inventory.

For automation, edit a copy of answers.json using yes, no or unsure. All questions describe the desired condition. Missing answers require review. Never put passwords, hostnames or configuration files in this tool. A mismatch or detected plugin can override a positive answer.

- Exit 0 means the answers support a private rehearsal.
- Exit 1 means review is needed.
- Exit 2 means invalid input.
- Exit 3 means the stock workflow is blocked. Resolve each finding separately.

## Database and attachments

An administrator can inspect checks.sql and run the six SELECT statements using an existing trusted read-only connection with full visibility into the local schema. Any positive count corresponds to a No for login, repos or schema. If queries fail or privileges limit visibility, use unsure. No counts are sent anywhere. Check production database settings and cipher key presence privately. Do not print their values.

Review the source attachment inventory against actual storage. A sampled download or an existing files directory cannot prove that every attachment exists. If uncertain, use unsure. The actual exporter checks referenced files and hashes the data. A database backup by itself cannot restore attachments.

## Next steps

Keep the original intact. Check custom themes, jobs, TLS, mail and identity integrations separately. Never erase a key or plugin just to pass the checker. Rehearse on a separate host and verify a rollback plan before moving traffic. See the [migration guide](https://ironlined.dev/redmine-migration.html). Ask ironlinedsupport@gmail.com about a different source version without sending configuration values, backups or customer data.

