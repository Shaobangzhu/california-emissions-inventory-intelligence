import { useEffect, useRef, type ReactNode } from "react";
import {
  BrowserRouter,
  Link,
  NavLink,
  Routes,
  Route,
  useLocation,
} from "react-router";
import logo from "./ceii-logo.svg";
import { Public } from "./Public";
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
          <span className="stamp">Research demo</span>
        </div>
      </header>
      <main className="shell" ref={main} id="main" tabIndex={-1}>
        {import.meta.env.MODE === "public" ? (
          <Public render={routes} />
        ) : (
          routes([
            <Overview />,
            <Dust key={size} />,
            <Method />,
            <Checks key={size} />,
            <Sources />,
          ])
        )}
      </main>
      <footer className="shell">
        <div className="between">
          <span>California Emissions Inventory Intelligence</span>
          <span>
            Independent research · No government affiliation or endorsement
          </span>
        </div>
        {import.meta.env.MODE === "public" ? (
          <p>
            Riverside County · 2023 · South Coast AQMD observations · CEII
            estimates using CARB factors · EPA and US Census Bureau geography
          </p>
        ) : (
          <Service />
        )}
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

function routes(pages: ReactNode[]) {
  return (
    <Routes>
      {views.map(([path], i) => (
        <Route key={path} path={path} element={pages[i]} />
      ))}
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
  );
}
