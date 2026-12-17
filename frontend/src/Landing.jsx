import { useRef, useState, useEffect } from 'react'
import { motion, useScroll, useTransform } from 'framer-motion'
const U = (id, w = 1200) => `https://images.unsplash.com/${id}?auto=format&fit=crop&w=${w}&q=80`
const IMG = { hero: U('photo-1460925895917-afdab827c52f'), office: U('photo-1486406146926-c627a92ad1ab'), charts: U('photo-1551288049-bebda4e38f71'), team: U('photo-1522071820081-009f0129c71c'), desk: U('photo-1497366216548-37526070297c'), laptop: U('photo-1517694712202-14dd9538aa97') }
const reveal = { initial: { opacity: 0, y: 40, scale: .97 }, whileInView: { opacity: 1, y: 0, scale: 1 }, viewport: { once: true, margin: '-80px' }, transition: { duration: .7 } }
export const Logo = () => <div className="flex items-center gap-2 font-extrabold"><svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M12 2l9 5v10l-9 5-9-5V7z M12 12l9-5 M12 12v10 M12 12L3 7"/></svg>DataSense AI</div>
export const Btn = ({ children, onClick, dark, plain }) => <motion.button whileHover="h" onClick={onClick} className={`group inline-flex items-center gap-2 px-6 py-3 text-sm font-semibold transition-colors ${dark ? 'bg-neutral-800 text-white hover:bg-neutral-600' : 'bg-neutral-200 text-[#111] hover:bg-neutral-400'}`}>{children}{!plain && <motion.span variants={{ h: { x: 6 } }}>&gt;</motion.span>}</motion.button>
export const Img = ({ src, alt, cls = '' }) => <div className={`overflow-hidden ${cls}`}><motion.img whileHover={{ scale: 1.05 }} transition={{ duration: .5 }} src={src} alt={alt} loading="lazy" className="w-full h-full object-cover grayscale hover:grayscale-0 transition-[filter] duration-500" /></div>

function Quote() {
  const words = 'Data is our expertise. We\u2019ll analyze it, so you can focus on yours.'.split(' ')
  return <section className="py-32 px-6 text-center max-w-5xl mx-auto"><h2 className="text-3xl md:text-6xl font-extrabold leading-tight">{words.map((w, i) => <motion.span key={i} initial={{ opacity: 0 }} whileInView={{ opacity: 1 }} viewport={{ once: true }} transition={{ delay: i * .08 }} className="inline-block mr-3">{w}</motion.span>)}</h2><p className="mt-8 text-gray-400">DataSense AI, Analytics Platform</p></section>
}
const SERVICES = [['Auto Data Upload', 'Upload CSV / Excel files in seconds', IMG.laptop], ['Auto Data Cleaning', 'Remove duplicates, fix missing values', IMG.desk], ['Interactive Dashboard', 'Bar, Line, Pie, Histogram charts', IMG.charts], ['Smart Filters', 'Filter by Date, Category, Region', IMG.hero], ['AI Insights', 'Professional English insights only', IMG.office], ['PDF & Excel Report', 'Download full report in one click', IMG.team]]
const CLIENTS = [['Global Solutions', IMG.office], ['Agile Tech', IMG.laptop], ['Innovation Company', IMG.desk], ['Savvy Bank', IMG.charts], ['Dynamic Digital', IMG.team], ['Key Securities', IMG.hero]]

export default function Landing({ onStart, onDemo }) {
  const ref = useRef(null), [blur, setBlur] = useState(false), [menu, setMenu] = useState(false)
  const { scrollYProgress } = useScroll({ target: ref, offset: ['start start', 'end start'] })
  const scale = useTransform(scrollYProgress, [0, 1], [1, 1.25])
  useEffect(() => { const f = () => setBlur(window.scrollY > 20); window.addEventListener('scroll', f); return () => window.removeEventListener('scroll', f) }, [])
  return <div>
    <nav className={`fixed top-0 inset-x-0 z-50 flex justify-between items-center px-6 md:px-12 py-4 transition ${blur ? 'bg-black/60 backdrop-blur-md' : ''}`}><Logo /><div className="hidden md:flex gap-8 text-sm text-gray-300"><a href="#profile">Company</a><a href="#services">Services</a><a href="#clients">Clients</a><a href="#contact">Contact</a></div><button aria-label="Menu" className="md:hidden text-2xl" onClick={() => setMenu(!menu)}>{menu ? '\u00d7' : '\u2261'}</button>{menu && <div onClick={() => setMenu(false)} className="md:hidden absolute top-full inset-x-0 bg-black flex flex-col gap-4 p-6 text-gray-200">{[['profile', 'Company'], ['services', 'Services'], ['clients', 'Clients'], ['contact', 'Contact']].map(([h, l]) => <a key={h} href={'#' + h}>{l}</a>)}</div>}</nav>
    <section ref={ref} className="min-h-screen grid md:grid-cols-2 items-center pt-24 overflow-hidden">
      <motion.div initial="h" animate="s" variants={{ s: { transition: { staggerChildren: .15 } } }} className="px-6 md:px-16 py-10">
        {[<h1 className="text-5xl md:text-7xl font-extrabold leading-[1.05]">Smart Data Analytics</h1>, <p className="mt-5 text-xl text-gray-400">Expertise. Insight. Value.</p>, <div className="mt-10 flex flex-wrap gap-4"><Btn onClick={onStart}>Upload Your Data</Btn><Btn dark onClick={onDemo}>View Demo Dashboard</Btn></div>].map((el, i) => <motion.div key={i} variants={{ h: { opacity: 0, y: 40, x: -40 }, s: { opacity: 1, y: 0, x: 0, transition: { duration: .7 } } }}>{el}</motion.div>)}
      </motion.div>
      <div className="h-[50vh] md:h-[80vh] overflow-hidden"><motion.img style={{ scale }} src={IMG.hero} alt="Laptop on a dark desk" className="w-full h-full object-cover " /></div>
    </section>
    <motion.section {...reveal} id="profile" className="grid md:grid-cols-2 gap-12 px-6 md:px-16 py-24 items-center"><Img src={IMG.office} alt="Office building" cls="h-80 md:h-[28rem]" /><div><h2 className="text-4xl md:text-5xl font-extrabold">Company Profile</h2><p className="mt-6 text-gray-400 max-w-md">DataSense AI is an automated analytics platform that turns raw CSV/Excel files into clean dashboards, insights and reports.</p><div className="mt-8"><Btn onClick={() => document.getElementById('services')?.scrollIntoView({ behavior: 'smooth' })}>Learn More</Btn></div></div></motion.section>
    <Quote />
    <section id="services" className="px-6 md:px-16 py-24 space-y-24"><h2 className="text-4xl md:text-5xl font-extrabold">Our Services</h2>
      {SERVICES.map(([t, d, im], i) => <motion.div key={t} {...reveal} className={`grid md:grid-cols-2 gap-10 items-center ${i % 2 ? 'md:[&>*:first-child]:order-2' : ''}`}><div><span className="text-gray-500 text-6xl font-extrabold">0{i + 1}</span><h3 className="text-2xl md:text-3xl font-extrabold mt-2">{t}</h3><p className="text-gray-400 mt-3">{d}</p></div><Img src={im} alt={t} cls="h-64 md:h-80" /></motion.div>)}</section>
    <section id="clients" className="bg-white text-[#111] px-6 md:px-16 py-24"><motion.h2 {...reveal} className="text-4xl md:text-5xl font-extrabold mb-12">Our Client Roster</motion.h2>
      <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-6">{CLIENTS.map(([n, im], i) => <motion.div key={n} initial={{ opacity: 0, y: 30 }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true }} transition={{ delay: i * .08 }} whileHover={{ y: -10, boxShadow: '0 20px 30px rgba(0,0,0,.25)' }}><Img src={im} alt={n} cls="h-56" /><div className="bg-black text-white p-4 font-semibold">{n}</div></motion.div>)}</div></section>
    <motion.section {...reveal} id="contact" className="px-6 md:px-16 py-24"><h2 className="text-4xl md:text-6xl font-extrabold mb-12">Let's work together.</h2><div className="grid md:grid-cols-2 gap-12"><Img src={IMG.team} alt="Team working" cls="h-80" /><div className="space-y-6 text-gray-300"><p><b className="block text-white">Mailing Address</b>Sector 36,Greater Noida, Uttar Pradesh 201301</p><p><b className="block text-white">Phone Number</b>+91 120 456 7890</p><p><b className="block text-white">Email Address</b>hello@datasense.ai</p></div></div></motion.section>
  </div>
}
