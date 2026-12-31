// In-app links.
//
// In the installed app, and in a browser, these are ordinary links (react-router's own).
//
// The one-file preview is different: it has no address to change, and the window that shows it (a chat app's file
// viewer, for example) takes every <a href> for a link to another website and offers to open it, which leads to
// an empty page. So in the preview the same thing is drawn without <a> and without href: it only moves inside the app.
import { Link as RouterLink, NavLink as RouterNavLink, useLocation, useNavigate, useResolvedPath } from 'react-router-dom';

function PreviewLink({ to, replace, state, onClick, className, children, ...rest }) {
  const navigate = useNavigate();
  const go = (event) => {
    onClick?.(event);
    if (!event.defaultPrevented) navigate(to, { replace, state });
  };
  const onKeyDown = (event) => {
    if (event.key !== 'Enter' && event.key !== ' ') return;
    event.preventDefault();
    navigate(to, { replace, state });
  };
  return (
    <span role="link" tabIndex={0} className={className} style={{ cursor: 'pointer' }} onClick={go} onKeyDown={onKeyDown} {...rest}>
      {children}
    </span>
  );
}

function PreviewNavLink({ to, end, className, children, ...rest }) {
  const { pathname } = useLocation();
  const path = useResolvedPath(to).pathname;
  const isActive = pathname === path || (!end && (path === '/' || pathname.startsWith(`${path}/`)));
  return (
    <PreviewLink to={to} className={typeof className === 'function' ? className({ isActive }) : className}
      aria-current={isActive ? 'page' : undefined} {...rest}>
      {typeof children === 'function' ? children({ isActive }) : children}
    </PreviewLink>
  );
}

export const Link = __DEMO__ ? PreviewLink : RouterLink;
export const NavLink = __DEMO__ ? PreviewNavLink : RouterNavLink;
