-- SuperTokens Core uses the same PostgreSQL server but an isolated database.
-- Core owns its schema and migrations; do not create or copy its tables here.
SELECT 'CREATE DATABASE supertokens'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'supertokens')\gexec
