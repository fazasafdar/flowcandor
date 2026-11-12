import type { ReactNode } from "react";

interface PanelProps {
  id: string;
  title: string;
  subtitle?: ReactNode;
  actions?: ReactNode;
  children: ReactNode;
  className?: string;
}

export function Panel({ id, title, subtitle, actions, children, className }: PanelProps) {
  return (
    <section className={`panel ${className ?? ""}`} aria-labelledby={`${id}-title`}>
      <header className="panel__header">
        <div>
          <h2 id={`${id}-title`} className="panel__title">
            {title}
          </h2>
          {subtitle ? <p className="panel__subtitle">{subtitle}</p> : null}
        </div>
        {actions ? <div className="panel__actions">{actions}</div> : null}
      </header>
      {children}
    </section>
  );
}
