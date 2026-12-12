-- Optional. Ask an administrator with complete metadata visibility.
-- Use only on the intended local bitnami_redmine database.
-- Counts above zero block the stock export. Partial privileges can hide objects.
SELECT COUNT(*) AS external_auth_sources FROM bitnami_redmine.auth_sources;
SELECT COUNT(*) AS repositories FROM bitnami_redmine.repositories;
SELECT COUNT(*) AS non_base_tables FROM information_schema.tables
 WHERE table_schema='bitnami_redmine' AND table_type <> 'BASE TABLE';
SELECT COUNT(*) AS triggers_found FROM information_schema.triggers
 WHERE trigger_schema='bitnami_redmine';
SELECT COUNT(*) AS routines_found FROM information_schema.routines
 WHERE routine_schema='bitnami_redmine';
SELECT COUNT(*) AS events_found FROM information_schema.events
 WHERE event_schema='bitnami_redmine';
