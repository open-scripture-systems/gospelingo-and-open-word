-- One row per signed-in reader of the optional Sign in with YouVersion; see worker.js.
-- Apply with: npx wrangler d1 execute ows-sync --remote --file=schema.sql
CREATE TABLE IF NOT EXISTS state (
  id TEXT PRIMARY KEY,   -- the YouVersion user id (yvp_id) from the verified id_token
  body TEXT NOT NULL,    -- {"v":1,"keys":{...},"at":"..."}: the reader's own progress and settings, strings only
  at INTEGER NOT NULL    -- last save, ms since 1970
) WITHOUT ROWID;
