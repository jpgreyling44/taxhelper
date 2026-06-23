/**
 * TaxHelper — Electron Main Process
 *
 * Launches the Python backend, waits for it to be ready,
 * then opens the app in a native window.
 */
const { app, BrowserWindow, Menu } = require('electron');
const path = require('path');
const { spawn } = require('child_process');
const http = require('http');

const PORT = 8010;
const BACKEND_URL = `http://localhost:${PORT}`;

let mainWindow = null;
let backendProcess = null;

// ─── Backend Management ─────────────────────────────────

function startBackend() {
  // Determine the backend directory
  const backendDir = app.isPackaged
    ? path.join(process.resourcesPath, 'backend')
    : path.join(__dirname, '..');

  const pythonCmd = process.platform === 'win32' ? 'python' : 'python3';

  console.log(`[TaxHelper] Starting backend in: ${backendDir}`);

  backendProcess = spawn(pythonCmd, ['main.py'], {
    cwd: backendDir,
    stdio: ['ignore', 'pipe', 'pipe'],
    shell: process.platform === 'win32',
  });

  backendProcess.stdout.on('data', (data) => {
    console.log(`[Backend] ${data.toString().trim()}`);
  });

  backendProcess.stderr.on('data', (data) => {
    const msg = data.toString().trim();
    if (msg) console.log(`[Backend] ${msg}`);
  });

  backendProcess.on('error', (err) => {
    console.error('[TaxHelper] Failed to start backend:', err.message);
  });

  backendProcess.on('exit', (code) => {
    console.log(`[TaxHelper] Backend exited with code ${code}`);
    if (app.isPackaged) app.quit();
  });
}

function waitForBackend(retries = 30) {
  return new Promise((resolve, reject) => {
    const check = (attempt) => {
      http
        .get(BACKEND_URL, (res) => {
          if (res.statusCode === 200) {
            resolve();
          } else if (attempt < retries) {
            setTimeout(() => check(attempt + 1), 500);
          } else {
            reject(new Error('Backend not ready'));
          }
        })
        .on('error', () => {
          if (attempt < retries) {
            setTimeout(() => check(attempt + 1), 500);
          } else {
            reject(new Error('Backend unreachable'));
          }
        });
    };
    check(0);
  });
}

// ─── Window Management ───────────────────────────────────

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1200,
    height: 800,
    minWidth: 375,
    minHeight: 600,
    title: 'TaxHelper',
    icon: path.join(__dirname, 'icons', 'icon.png'),
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      nodeIntegration: false,
      contextIsolation: true,
    },
    backgroundColor: '#0f1117',
    show: false,
  });

  // Native-looking menu for desktop
  const menuTemplate = [
    {
      label: 'TaxHelper',
      submenu: [
        { role: 'about' },
        { type: 'separator' },
        { role: 'hide' },
        { role: 'hideOthers' },
        { role: 'unhide' },
        { type: 'separator' },
        { role: 'quit' },
      ],
    },
    {
      label: 'Edit',
      submenu: [
        { role: 'undo' },
        { role: 'redo' },
        { type: 'separator' },
        { role: 'cut' },
        { role: 'copy' },
        { role: 'paste' },
        { role: 'selectAll' },
      ],
    },
    {
      label: 'View',
      submenu: [
        { role: 'reload' },
        { role: 'forceReload' },
        { role: 'toggleDevTools' },
        { type: 'separator' },
        { role: 'resetZoom' },
        { role: 'zoomIn' },
        { role: 'zoomOut' },
        { type: 'separator' },
        { role: 'togglefullscreen' },
      ],
    },
    {
      label: 'Navigate',
      submenu: [
        {
          label: 'Dashboard',
          click: () => mainWindow.loadURL(`${BACKEND_URL}/`),
        },
        {
          label: 'Upload Documents',
          click: () => mainWindow.loadURL(`${BACKEND_URL}/documents`),
        },
        {
          label: 'Transactions',
          click: () => mainWindow.loadURL(`${BACKEND_URL}/transactions`),
        },
        {
          label: 'Calculator',
          click: () => mainWindow.loadURL(`${BACKEND_URL}/calculator`),
        },
        { type: 'separator' },
        {
          label: 'Back',
          accelerator: 'CmdOrCtrl+[',
          click: () => mainWindow.webContents.goBack(),
        },
        {
          label: 'Forward',
          accelerator: 'CmdOrCtrl+]',
          click: () => mainWindow.webContents.goForward(),
        },
      ],
    },
    {
      label: 'Window',
      submenu: [
        { role: 'minimize' },
        { role: 'zoom' },
        { type: 'separator' },
        { role: 'front' },
      ],
    },
  ];

  const menu = Menu.buildFromTemplate(menuTemplate);
  Menu.setApplicationMenu(menu);

  mainWindow.loadURL(BACKEND_URL);

  mainWindow.once('ready-to-show', () => {
    mainWindow.show();
  });

  mainWindow.on('closed', () => {
    mainWindow = null;
  });
}

// ─── App Lifecycle ───────────────────────────────────────

app.whenReady().then(async () => {
  startBackend();

  try {
    await waitForBackend();
    console.log('[TaxHelper] Backend ready');
    createWindow();
  } catch (err) {
    console.error('[TaxHelper] Backend failed to start:', err.message);
    // Try to create window anyway — might still work
    createWindow();
  }

  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow();
  });
});

app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') app.quit();
});

app.on('before-quit', () => {
  if (backendProcess) {
    console.log('[TaxHelper] Shutting down backend...');
    if (process.platform === 'win32') {
      spawn('taskkill', ['/pid', backendProcess.pid.toString(), '/f', '/t']);
    } else {
      backendProcess.kill('SIGTERM');
    }
  }
});
