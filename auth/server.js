const fs = require('node:fs');
const http = require('node:http');
const path = require('node:path');
const express = require('express');
const jwt = require('jsonwebtoken');
const supertokens = require('supertokens-node');
const Session = require('supertokens-node/recipe/session');
const { verifySession } = require('supertokens-node/recipe/session/framework/express');
const EmailPassword = require('supertokens-node/recipe/emailpassword');
const { middleware, errorHandler } = require('supertokens-node/framework/express');

const required = (name) => {
  const value = process.env[name];
  if (!value) throw new Error(`${name} is required`);
  return value;
};
const coreUrl = required('SUPERTOKENS_CONNECTION_URI').replace(/\/$/, '');
const postgrestUrl = required('POSTGREST_URL').replace(/\/$/, '');
const jwtSecret = required('POSTGREST_JWT_SECRET');
const apiKey = required('SUPERTOKENS_API_KEY');
const appName = process.env.SUPERTOKENS_APP_NAME || 'Geo-Zone';
const apiDomain = required('SUPERTOKENS_API_DOMAIN');
const websiteDomain = required('SUPERTOKENS_WEBSITE_DOMAIN');
const port = Number(process.env.PORT || 8080);
const distDir = process.env.ZONE_UI_DIR || path.join(__dirname, 'dist');
const loginFile = path.join(__dirname, 'login.html');

supertokens.init({
  framework: 'express',
  supertokens: { connectionURI: coreUrl, apiKey },
  appInfo: {
    appName,
    apiDomain,
    websiteDomain,
    apiBasePath: '/auth',
    websiteBasePath: '/auth',
  },
  recipeList: [
    EmailPassword.init(),
    Session.init({ cookieSecure: process.env.SUPERTOKENS_COOKIE_SECURE !== 'false' }),
  ],
});

const app = express();
app.set('trust proxy', 1);
app.use(express.json({ limit: '2mb' }));

app.get('/health', (_req, res) => res.json({ ok: true }));
app.get('/ready', async (_req, res) => {
  try {
    const response = await fetch(`${coreUrl}/hello`);
    if (!response.ok) throw new Error(`Core returned ${response.status}`);
    res.json({ ok: true, auth: 'supertokens' });
  } catch (error) {
    res.status(503).json({ ok: false, error: error.message });
  }
});

// SuperTokens owns /auth/* session and email/password endpoints.
app.use(middleware());

app.get('/auth', (_req, res) => res.sendFile(loginFile));

async function sessionOrRedirect(req, res, next) {
  const session = await Session.getSession(req, res, { sessionRequired: false });
  if (!session) return res.redirect('/auth');
  req.zoneSession = session;
  next();
}

app.get('/', sessionOrRedirect, (_req, res) => res.sendFile(path.join(distDir, 'index.html')));
app.use('/assets', sessionOrRedirect, express.static(path.join(distDir, 'assets')));

function databaseToken(role) {
  return jwt.sign({ role }, jwtSecret, { algorithm: 'HS256', expiresIn: '60s' });
}

async function proxyDatabase(req, res) {
  const session = req.zoneSession || await Session.getSession(req, res, { sessionRequired: true });
  if (!session) return;
  const pathName = req.path.replace(/^\/editor(?=\/|$)/, '') || '/';
  const target = `${postgrestUrl}${pathName}${req.url.includes('?') ? req.url.slice(req.url.indexOf('?')) : ''}`;
  const editor = req.path.startsWith('/editor/');
  const headers = { Accept: req.get('accept') || 'application/json', Authorization: `Bearer ${databaseToken(editor ? 'zone_editor' : 'zone_reader')}` };
  if (req.get('content-type')) headers['Content-Type'] = req.get('content-type');
  const body = ['GET', 'HEAD'].includes(req.method) ? undefined : JSON.stringify(req.body || {});
  try {
    const response = await fetch(target, { method: req.method, headers, body });
    res.status(response.status);
    response.headers.forEach((value, key) => {
      if (!['connection', 'content-encoding', 'transfer-encoding'].includes(key)) res.setHeader(key, value);
    });
    res.send(Buffer.from(await response.arrayBuffer()));
  } catch (error) {
    res.status(502).json({ message: `Database API unavailable: ${error.message}` });
  }
}

app.use('/api', verifySession(), proxyDatabase);
app.use(errorHandler());

http.createServer(app).listen(port, '0.0.0.0', () => {
  console.log(`Geo-Zone auth gateway listening on ${port}`);
});
