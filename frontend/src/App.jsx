import { Component, useState } from 'react'
import Landing from './Landing.jsx'
import Workspace from './Workspace.jsx'
class Boundary extends Component {
  state = { e: false }
  static getDerivedStateFromError() { return { e: true } }
  render() { return this.state.e ? <div className="min-h-screen grid place-items-center text-center p-6"><div><h1 className="text-3xl font-extrabold">Something went wrong</h1><button className="mt-6 px-6 py-3 bg-neutral-200 text-[#111] font-semibold" onClick={() => location.reload()}>Reload page</button></div></div> : this.props.children }
}
export default function App() {
  const [view, setView] = useState('home')
  return <Boundary>{view === 'home' ? <Landing onStart={() => setView('app')} onDemo={() => setView('demo')} /> : <Workspace key={view} demo={view === 'demo'} onExit={() => setView('home')} />}</Boundary>
}
