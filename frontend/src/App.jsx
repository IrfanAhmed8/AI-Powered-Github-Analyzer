import { Routes, Route } from 'react-router-dom'
import Home from './pages/Home'
import AllRepo from './pages/AllRepo'
import Analysis from './pages/Analysis'
import Chat from './pages/chat'
function App() {
  return (
    <Routes>
      <Route path="/" element={<Home />} />
      <Route path="/getRepo" element={<AllRepo/>} />
      <Route path="/analysis" element={<Analysis />} />
      <Route path="/chat" element={<Chat />} />
    </Routes>
  )
}

export default App