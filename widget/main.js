const { app, BrowserWindow, screen, ipcMain, Menu } = require('electron');
const path = require('path');
const fs   = require('fs');

const SETTINGS = path.join(app.getPath('userData'), 'advent_position.json');

function loadPos() {
  try { return JSON.parse(fs.readFileSync(SETTINGS, 'utf8')); }
  catch { return null; }
}

function savePos(x, y) {
  try { fs.writeFileSync(SETTINGS, JSON.stringify({ x, y })); }
  catch {}
}

let win;

// Reactor-only dimensions
const REACTOR_W = 145;
const REACTOR_H = 145;

// Expanded dimensions (with chat panel)
const EXPANDED_W = 380;
const EXPANDED_H = 480;

function createWindow() {
  const { width, height } = screen.getPrimaryDisplay().workAreaSize;
  const saved = loadPos();
  const wx = saved ? saved.x : width  - 165;
  const wy = saved ? saved.y : height - 165;

  win = new BrowserWindow({
    width:           REACTOR_W,
    height:          REACTOR_H,
    x:               wx,
    y:               wy,
    transparent:     true,
    frame:           false,
    alwaysOnTop:     true,
    resizable:       true,
    minWidth:        REACTOR_W,
    minHeight:       REACTOR_H,
    skipTaskbar:     true,
    hasShadow:       false,
    backgroundColor: '#00000000',
    webPreferences: {
      nodeIntegration:  true,
      contextIsolation: false,
    }
  });

  win.loadFile(path.join(__dirname, 'renderer', 'index.html'));

  // Save position when dragged
  win.on('moved', () => {
    const [x, y] = win.getPosition();
    savePos(x, y);
  });

  // Context menu (right-click)
  ipcMain.on('show-context-menu', () => {
    Menu.buildFromTemplate([
      { label: 'ADVENT',   enabled: false },
      { type:  'separator' },
      { label: 'Quit',     click: () => app.quit() }
    ]).popup({ window: win });
  });

  // Resize window when chat panel is toggled
  ipcMain.on('toggle-chat', (_, expanded) => {
    const bounds = win.getBounds();
    const display = screen.getDisplayNearestPoint({ x: bounds.x, y: bounds.y }).workArea;

    if (expanded) {
      let newX = bounds.x;
      let newY = bounds.y;

      if (newX + EXPANDED_W > display.x + display.width) {
        newX = display.x + display.width - EXPANDED_W;
      }
      if (newY + EXPANDED_H > display.y + display.height) {
        newY = display.y + display.height - EXPANDED_H;
      }

      win.setBounds({ x: newX, y: newY, width: EXPANDED_W, height: EXPANDED_H });
    } else {
      win.setSize(REACTOR_W, REACTOR_H);
    }
  });

  // Custom move for frameless window
  ipcMain.on('move-window', (_, dx, dy) => {
    const bounds = win.getBounds();
    win.setPosition(bounds.x + dx, bounds.y + dy);
  });

  // Custom resize for frameless window
  ipcMain.on('resize-window', (_, w, h) => {
    win.setSize(Math.max(w, REACTOR_W), Math.max(h, REACTOR_H));
  });

  // Quit app from widget action menu
  ipcMain.on('quit-app', () => {
    app.quit();
  });
}

app.whenReady().then(createWindow);
app.on('window-all-closed', () => app.quit());