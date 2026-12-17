import { useEffect,useState } from 'react';
// Says whether an element is on screen. With once, it stays true after the first time.
export const useInView=(ref,{once=true,margin='0px 0px -18% 0px',threshold=0}={})=>{
 const [seen,setSeen]=useState(false);
 useEffect(()=>{
  const element=ref.current;if(!element)return;
  if(!('IntersectionObserver' in window)){setSeen(true);return}
  const observer=new IntersectionObserver(([entry])=>{if(entry.isIntersecting){setSeen(true);if(once)observer.disconnect()}else if(!once)setSeen(false)},{rootMargin:margin,threshold});
  observer.observe(element);return()=>observer.disconnect();
 },[ref,once,margin,threshold]);
 return seen;
};
export const useReducedMotion=()=>{
 const query='(prefers-reduced-motion: reduce)';const [reduced,setReduced]=useState(()=>window.matchMedia?.(query).matches||false);
 useEffect(()=>{const media=window.matchMedia?.(query);if(!media)return;const change=()=>setReduced(media.matches);media.addEventListener('change',change);return()=>media.removeEventListener('change',change)},[]);
 return reduced;
};
