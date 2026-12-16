# Can a Metabase dashboard survive a fresh restore?

A recent upload receipt can coexist with an unusable backup. Choose a dashboard with a saved question, one filter and a collection that restricts access. Record the expected result for a fixed date range and the roles allowed to open it. Use synthetic data for a first rehearsal.

1. Decide how many hours of changes you could afford to lose. On Ironlined Metabase, copy only the backup status file to a private working directory. Keep credentials and recovery keys separate.
2. From this repository with Python 3.11 or newer, test a 24-hour target.

```sh
python3 checks/backup_check.py /path/to/backup-status.json --max-hours 24
```

3. Verify the remote object and required key are available to the intended operator. For other self-hosted installations, use your own backup inventory and the matching Metabase version.
4. Restore into a new isolated environment. Block scheduled sends and outbound notifications. Point the copy at an isolated application database and safe test data sources. Backing up Metabase metadata does not back up an external warehouse.
5. Open the dashboard as an authorized reader and compare the fixed-period result. Test a second account without collection access. Check saved questions, the filter and data source credentials separately.
6. Time the exercise to the first verified query. Record the age of the recovered changes. If the result or permissions differ, investigate before reconnecting production traffic. Remove the isolated resources.

Use the [recovery worksheet](https://ironlined.dev/metabase-recovery-targets.html) to compare the timing with your requirements. Ironlined sells a Metabase AMI. No subscription is required for the worksheet or local receipt check.
