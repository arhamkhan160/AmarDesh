import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import '../wake.js'
import App from './App.jsx'
import '../road.css'
import './app.css'

createRoot(document.getElementById('root')).render(<StrictMode><App /></StrictMode>)
