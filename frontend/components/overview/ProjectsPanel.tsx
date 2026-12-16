"use client";

import { Fragment, useState } from "react";

import { formatDate } from "../../lib/dates";
import { formatAge, formatCount } from "../../lib/format";
import type { ProjectSummary } from "../../lib/types";
import { AlertIcon, ChevronIcon, FlagIcon } from "../ui/Icons";
import { Panel } from "../ui/Panel";
import { EmptyMessage } from "../ui/States";
import { StatusPill } from "../ui/StatusPill";

const FLAG_TONE = { target_date_passed: "critical", has_blocked_items: "critical", due_soon: "warning" } as const;

function Flags({ project }: { project: ProjectSummary }) {
  if (!project.flags.length) return null;
  return (
    <span className="flags">
      {project.flags.map((flag) => (
        <span key={flag.code} className={`flag flag--${FLAG_TONE[flag.code]}`}>
          {flag.code === "due_soon" ? <FlagIcon /> : <AlertIcon />}
          {flag.label}
        </span>
      ))}
    </span>
  );
}

export function ProjectsPanel({ projects }: { projects: ProjectSummary[] }) {
  const [expanded, setExpanded] = useState<string | null>(null);

  return (
    <Panel
      id="projects"
      title="Active projects and work in progress"
      subtitle="Projects with open work at the end of the period. Select a project to see its open items."
    >
      {projects.length === 0 ? (
        <EmptyMessage>No projects had open work at the end of this period.</EmptyMessage>
      ) : (
        <div className="table-scroll">
          <table className="table projects">
            <thead>
              <tr>
                <th scope="col">Project</th>
                <th scope="col">Progress</th>
                <th scope="col" className="num">In progress</th>
                <th scope="col" className="num">Blocked</th>
                <th scope="col" className="num">Open PRs</th>
                <th scope="col" className="num">Done in period</th>
                <th scope="col">Target date</th>
              </tr>
            </thead>
            <tbody>
              {projects.map((project) => {
                const isOpen = expanded === project.key;
                const detailId = `project-${project.key}-items`;
                return (
                  <Fragment key={project.key}>
                    <tr className={`projects__row ${isOpen ? "is-open" : ""}`}>
                      <th scope="row">
                        <button
                          type="button"
                          className="projects__toggle"
                          aria-expanded={isOpen}
                          aria-controls={detailId}
                          onClick={() => setExpanded(isOpen ? null : project.key)}
                        >
                          <ChevronIcon className="projects__chevron" />
                          <span>{project.name}</span>
                        </button>
                      </th>
                      <td>
                        <span className="progress" title={`${project.done_items} of ${project.total_items} items done`}>
                          <span className="progress__track" aria-hidden="true">
                            <span className="progress__fill" style={{ width: `${project.percent_complete}%` }} />
                          </span>
                          <span className="progress__text">
                            {project.percent_complete}%{" "}
                            <span className="muted">
                              ({formatCount(project.done_items)}/{formatCount(project.total_items)})
                            </span>
                          </span>
                        </span>
                      </td>
                      <td className="num">{formatCount(project.in_progress)}</td>
                      <td className="num">{formatCount(project.blocked)}</td>
                      <td className="num">{formatCount(project.open_pull_requests)}</td>
                      <td className="num">{formatCount(project.completed_in_range)}</td>
                      <td>
                        <span className="projects__target">
                          {project.target_date ? formatDate(project.target_date) : <span className="muted">No target</span>}
                          <Flags project={project} />
                        </span>
                      </td>
                    </tr>
                    {isOpen ? (
                      <tr className="projects__detail" id={detailId}>
                        <td colSpan={7}>
                          <ul className="items">
                            {project.open_items.map((item) => (
                              <li key={item.key} className="items__row">
                                <span className="items__key">{item.key}</span>
                                <span className="items__title">{item.title}</span>
                                <StatusPill status={item.status} label={item.status_label} />
                                <span className="items__age">{formatAge(item.days_in_status)} in status</span>
                              </li>
                            ))}
                          </ul>
                        </td>
                      </tr>
                    ) : null}
                  </Fragment>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </Panel>
  );
}
