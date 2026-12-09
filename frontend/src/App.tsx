import { useState } from 'react'
import {Route, Routes} from "react-router-dom"

import './App.css'

import ConversationPage from './pages/conversationPage'
import ComplaintPage from './pages/complaintPage'

function App() {
  return (
    <main>

      <Routes>
        <Route path="/" element={<ComplaintPage/>}/>
        <Route path="/ConversationPage/:complaintId" element={<ConversationPage/>}/>
      </Routes>
      
    </main>
  );
};

export default App
