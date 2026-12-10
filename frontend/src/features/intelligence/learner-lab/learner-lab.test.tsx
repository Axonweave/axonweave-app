import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { StudyTrackingCard } from "./study-tracking-card";
import { WhyStuck } from "./why-stuck";
import { RevisionPlanCard } from "./revision-plan-card";

vi.mock("@/hooks/use-toast", () => ({ useToast: () => ({ toast: vi.fn() }) }));

const api = vi.hoisted(() => ({
  settings: vi.fn(),
  setTracking: vi.fn(),
  profile: vi.fn(),
  deleteAll: vi.fn(),
  diagnosis: vi.fn(),
  revisionPlan: vi.fn(),
}));
vi.mock("@/lib/api/intelligence/learner-lab", () => ({ learnerLabApi: api }));

const flags = vi.hoisted(() => ({ on: new Set<string>() }));
vi.mock("../shared/use-flags", () => ({
  useFlags: () => ({ isOn: (k: string) => flags.on.has(k), ready: true }),
}));

const off = { available: false, tracking_enabled: false, decided: false, event_count: 0 };
const on = { available: true, tracking_enabled: false, decided: false, event_count: 0 };

beforeEach(() => {
  Object.values(api).forEach((f) => f.mockReset());
  flags.on = new Set([
    "learner_lab.event_log",
    "learner_lab.diagnosis",
    "learner_lab.revision_plan",
  ]);
});

describe("StudyTrackingCard", () => {
  it("renders nothing while the feature is off on the server", async () => {
    flags.on.clear();
    api.settings.mockResolvedValue(off);
    const { container } = render(<StudyTrackingCard />);
    await waitFor(() => expect(api.settings).toHaveBeenCalled());
    expect(container).toBeEmptyDOMElement();
  });

  it("starts unchecked and turns tracking on only when the learner ticks it", async () => {
    api.settings.mockResolvedValue(on);
    api.setTracking.mockResolvedValue({ ...on, tracking_enabled: true, decided: true });
    render(<StudyTrackingCard />);
    const box = await screen.findByRole("checkbox", { name: /learn from how i study/i });
    expect(box).not.toBeChecked();
    fireEvent.click(box);
    await waitFor(() => expect(api.setTracking).toHaveBeenCalledWith(true));
    await waitFor(() => expect(box).toBeChecked());
  });

  it("disables deleting when nothing is recorded", async () => {
    api.settings.mockResolvedValue(on);
    render(<StudyTrackingCard />);
    expect(await screen.findByRole("button", { name: /delete my study history/i })).toBeDisabled();
  });
});

describe("WhyStuck", () => {
  it("is hidden when the feature is off", () => {
    flags.on.clear();
    const { container } = render(<WhyStuck subjectId="s" nodeId="n" />);
    expect(container).toBeEmptyDOMElement();
  });

  it("lists suspects with their path and the not-a-verdict note", async () => {
    api.settings.mockResolvedValue(on);
    api.diagnosis.mockResolvedValue({
      concept_id: "n",
      name: "Percent",
      note: "These are possible starting points.",
      suspects: [
        {
          concept_id: "f",
          name: "Fractions",
          suspicion: 0.6,
          path: ["Fractions", "Percent"],
          reason: "mastery 0.20",
        },
      ],
    });
    render(<WhyStuck subjectId="s" nodeId="n" />);
    fireEvent.click(await screen.findByRole("button", { name: /why might i be stuck/i }));
    expect(await screen.findByText("Fractions")).toBeInTheDocument();
    expect(screen.getByText(/Fractions → Percent/)).toBeInTheDocument();
    expect(screen.getByText(/possible starting points/)).toBeInTheDocument();
  });
});

describe("RevisionPlanCard", () => {
  it("is hidden when the feature is off", () => {
    flags.on.clear();
    const { container } = render(<RevisionPlanCard subjectId="s" />);
    expect(container).toBeEmptyDOMElement();
  });

  it("asks for the chosen minutes and lists the plan", async () => {
    api.settings.mockResolvedValue(on);
    api.revisionPlan.mockResolvedValue({
      budget_minutes: 30,
      total_minutes: 12,
      practised_concepts: 2,
      items: [
        { concept_id: "a", name: "Fractions", minutes: 6, predicted_recall: 0.4, reason: "" },
      ],
    });
    render(<RevisionPlanCard subjectId="s" />);
    fireEvent.change(await screen.findByLabelText("I have"), { target: { value: "30" } });
    fireEvent.click(screen.getByRole("button", { name: /plan my revision/i }));
    expect(await screen.findByText("Fractions")).toBeInTheDocument();
    expect(api.revisionPlan).toHaveBeenCalledWith("s", 30);
    expect(screen.getByText(/nothing is scheduled/i)).toBeInTheDocument();
  });

  it("says so when there is nothing to revise", async () => {
    api.settings.mockResolvedValue(on);
    api.revisionPlan.mockResolvedValue({
      budget_minutes: 20,
      total_minutes: 0,
      practised_concepts: 0,
      items: [],
    });
    render(<RevisionPlanCard subjectId="s" />);
    fireEvent.click(await screen.findByRole("button", { name: /plan my revision/i }));
    expect(await screen.findByText(/nothing to revise yet/i)).toBeInTheDocument();
  });
});
