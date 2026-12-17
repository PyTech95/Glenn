import { Link } from 'react-router-dom';
import { useSite,localPath } from '../lib/context';

// Text format: '## ' headings, '- ' lists, **bold** and [text](/page/) links. Same rules as backend/richtext.py.
const TOKENS=/(\*\*[^*]+\*\*|\[[^\]]+\]\((?:\/(?!\/)[^)\s]*|https:\/\/[^)\s]+)\))/;
const Inline=({text})=>{const {lang}=useSite();return text.split(TOKENS).map((part,i)=>{
 if(part.startsWith('**')&&part.endsWith('**')&&part.length>4)return <strong key={i}>{part.slice(2,-2)}</strong>;
 const link=part.match(/^\[([^\]]+)\]\(([^)]+)\)$/);
 if(link)return link[2].startsWith('/')?<Link key={i} to={localPath(link[2],lang)}>{link[1]}</Link>:<a key={i} href={link[2]} target="_blank" rel="noopener noreferrer">{link[1]}</a>;
 return part;
})};
export const Prose=({text=''})=>{
 const marked=text.startsWith('## ')||text.includes('\n## ');
 return <div className="prose">{text.split('\n\n').map(p=>p.trim()).filter(Boolean).map((p,i)=>{
  if(p.startsWith('## '))return <h2 data-testid={`content-heading-${i}`} key={i}>{p.slice(3)}</h2>;
  const lines=p.split('\n');
  if(lines.every(l=>l.startsWith('- ')))return <ul key={i}>{lines.map((l,j)=><li key={j}><Inline text={l.slice(2)}/></li>)}</ul>;
  if(!marked&&p.length<90&&!p.includes('. '))return <h2 data-testid={`content-heading-${i}`} key={i}>{p}</h2>;
  return <p data-testid={`content-paragraph-${i}`} key={i}><Inline text={p}/></p>;
 })}</div>};
