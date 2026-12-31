import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import App from './App.jsx';
import { initStorage } from './lib/storage.js';
import './styles.css';

// Saved values (who is signed in, the language, the basket) are read before the first screen is drawn.
initStorage().finally(() => {
  createRoot(document.getElementById('root')).render(<StrictMode><App /></StrictMode>);
});
