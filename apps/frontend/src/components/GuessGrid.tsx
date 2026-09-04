import { Tile, type TileState } from "./Tile";
import { chunkByWords } from "../game/logic";

export interface Cell {
  char: string;
  state: TileState;
}

interface GuessRowProps {
  cells: Cell[]; // length === sum(lens); one entry per judged letter
  lens: number[];
  article?: string | null;
  /** per word: '_' = judged slot (consumes a cell), any other char = pre-filled literal. */
  templates?: string[] | null;
  size?: number;
  showMark?: boolean;
  animate?: boolean;
}

/** Renders one answer row: [article] word1 [space] word2 [space] … with the
 *  article, spaces, digits and punctuation pre-filled as locked / spacer tiles.
 *  Judged letter cells fill the '_' slots of each word template in order. */
export function GuessRow({
  cells,
  lens,
  article,
  templates,
  size = 40,
  showMark = false,
  animate = false,
}: GuessRowProps) {
  const words = chunkByWords(cells, lens);
  const spacerFor = Math.round(size);
  return (
    <div style={{ display: "flex", alignItems: "center", gap: Math.round(size * 0.14), flexWrap: "wrap" }}>
      {article && <Tile char={article} state="locked" size={size} />}
      {words.map((word, wi) => {
        const tmpl = templates?.[wi];
        let judged = 0;
        const tiles = tmpl
          ? [...tmpl].map((ch, ci) => {
              if (ch === "_") {
                const c = word[judged++] ?? { char: "", state: "empty" as TileState };
                return <Tile key={ci} char={c.char} state={c.state} size={size} showMark={showMark} animateIn={animate} />;
              }
              return <Tile key={ci} char={ch} state="locked" size={size} />;
            })
          : word.map((c, ci) => (
              <Tile key={ci} char={c.char} state={c.state} size={size} showMark={showMark} animateIn={animate} />
            ));
        return (
          <div key={wi} style={{ display: "flex", alignItems: "center", gap: Math.round(size * 0.14) }}>
            {wi > 0 && <Tile state="spacer" size={spacerFor} />}
            <div className="grid-word" style={{ gap: Math.max(3, Math.round(size * 0.14)) }}>
              {tiles}
            </div>
          </div>
        );
      })}
    </div>
  );
}

/** Build the "active" input row cells from the letters typed so far. */
export function activeCells(typed: string, total: number): Cell[] {
  const cells: Cell[] = [];
  for (let i = 0; i < total; i++) {
    let state: TileState = "empty";
    if (i < typed.length) state = "input";
    else if (i === typed.length) state = "cursor";
    cells.push({ char: typed[i] ?? "", state });
  }
  return cells;
}

/** Hard-mode variant: locked positions show as correct; user input fills the rest. */
export function activeCellsHardMode(
  userInput: string,
  total: number,
  locked: (string | null)[],
): Cell[] {
  const cells: Cell[] = [];
  let ui = 0;
  let cursorPlaced = false;
  for (let i = 0; i < total; i++) {
    if (locked[i]) {
      cells.push({ char: locked[i]!, state: "correct" });
    } else if (ui < userInput.length) {
      cells.push({ char: userInput[ui], state: "input" });
      ui++;
    } else if (!cursorPlaced) {
      cells.push({ char: "", state: "cursor" });
      cursorPlaced = true;
    } else {
      cells.push({ char: "", state: "empty" });
    }
  }
  return cells;
}
