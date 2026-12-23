import { useEffect, useRef } from "react";
import {
  BrowserRouter,
  Link,
  NavLink,
  Routes,
  Route,
  useLocation,
} from "react-router";
import logo from "./ceii-logo.svg";
import { Service } from "./Service";
import { Overview } from "./Overview";
import { Dust, Method, Checks } from "./Inventory";
import { Sources } from "./Sources";
import { useSize } from "./ui";

const views = [
  ["/", "Overview", "Overview"],
  ["/road-dust", "Road dust", "Road dust"],
  ["/method", "How it works", "Method"],
  ["/checks", "Data checks", "Checks"],
  ["/sources", "Sources", "Sources"],
] as const;
function Explorer() {
  const { pathname } = useLocation();
  const previous = useRef(pathname);
  const main = useRef<HTMLElement>(null);
  const size = useSize();
  const search = size === "PM2.5" ? "?pm=fine" : "";
  useEffect(() => {
    document.title =
      (views.find((x) => x[0] === pathname)?.[1] ?? "Page unavailable") +
      " · CEII";
    if (previous.current === pathname) return;
    previous.current = pathname;
    main.current?.focus({ preventScroll: true });
    window.scrollTo(0, 0);
  }, [pathname]);
  return (
    <>
      <a className="skip" href="#main">
        Skip to content
      </a>
      <header>
        <div className="shell top between">
          <Link
            aria-label="California Emissions Inventory Intelligence home"
            to="/"
          >
            <img alt="" src={logo} />
          </Link>
          <nav aria-label="Main">
            {views.map(([path, label, short]) => (
              <NavLink key={path} to={path + search} end>
                <span className="long">{label}</span>
                <span className="short">{short}</span>
              </NavLink>
            ))}
          </nav>
          <span className="stamp">Research preview</span>
        </div>
      </header>
      <main className="shell" ref={main} id="main" tabIndex={-1}>
        <Routes>
          <Route path="/" element={<Overview />} />
          <Route path="/road-dust" element={<Dust key={size} />} />
          <Route path="/method" element={<Method />} />
          <Route path="/checks" element={<Checks key={size} />} />
          <Route path="/sources" element={<Sources />} />
          <Route
            path="*"
            element={
              <>
                <h1>Page unavailable</h1>
                <Link to="/">Return to Overview</Link>
              </>
            }
          />
        </Routes>
      </main>
      <footer className="shell">
        <div className="between">
          <span>California Emissions Inventory Intelligence</span>
          <span>
            Independent research · No government affiliation or endorsement
          </span>
        </div>
        <Service />
      </footer>
    </>
  );
}
export function App() {
  return (
    <BrowserRouter>
      <Explorer />
    </BrowserRouter>
  );
}
