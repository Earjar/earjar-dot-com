import './App.css'
import RouteProvider from './routes/RouteProvider'
import { ParentWrapper, HeaderTools, Footer } from "./components/index.ts";
import "@earjar/react-buttons/dist/index.css";
import { GlobalContextProvider } from './context/UIContext.tsx';
import { BrowserRouter } from 'react-router-dom';

function App() {
  return (
    <BrowserRouter>
      <GlobalContextProvider>
        <ParentWrapper>
          <HeaderTools />
          <RouteProvider />
          <Footer />
        </ParentWrapper>
      </GlobalContextProvider>
    </BrowserRouter>
  );
}
export default App;