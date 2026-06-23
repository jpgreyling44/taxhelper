/**
 * TaxHelper — Preload Script
 * Bridges secure communication between renderer and main process.
 */
const { contextBridge } = require('electron');

contextBridge.exposeInMainWorld('taxhelper', {
  platform: process.platform,
  isElectron: true,
});
