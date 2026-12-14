import { createRoot } from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import '@fontsource-variable/anek-devanagari'
import './index.css'
import App from './App'
import { AppProvider } from './state'

createRoot(document.getElementById('root')).render(
  <BrowserRouter>
    <AppProvider><App /></AppProvider>
  </BrowserRouter>,
)
