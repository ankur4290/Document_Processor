import { BrowserRouter, Routes, Route } from 'react-router-dom';
import Dash from './components/Dashboard';
import DocView from './components/DocumentDetail';

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Dash />} />
        <Route path="/doc/:id" element={<DocView />} />
      </Routes>
    </BrowserRouter>
  );
}
