import React from 'react'; import ReactDOM from 'react-dom/client'; import {QueryClient,QueryClientProvider} from '@tanstack/react-query'; import {BrowserRouter} from 'react-router-dom'; import App from './shell'; import './style.css'; import './responsive.css';
const qc=new QueryClient({defaultOptions:{queries:{staleTime:10000,retry:1}}});
ReactDOM.createRoot(document.getElementById('root')!).render(<React.StrictMode><QueryClientProvider client={qc}><BrowserRouter basename={import.meta.env.BASE_URL}><App/></BrowserRouter></QueryClientProvider></React.StrictMode>);
