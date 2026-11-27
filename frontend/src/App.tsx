import './App.css'
import RouteProvider from './routes/RouteProvider'
import { ParentWrapper } from "./components/index.ts";
import "@earjar/react-buttons/dist/index.css";
import { GlobalContextProvider } from './context/UIContext.tsx';

function App() {
  return (
    <GlobalContextProvider>
      <ParentWrapper>
        <RouteProvider />
      </ParentWrapper>
    </GlobalContextProvider>
  );
}
export default App;