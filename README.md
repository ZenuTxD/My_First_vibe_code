# My video team

Four Claude agents that research, make and edit videos on your own computer. You chat with the leader; it runs the other three. You finish the video in CapCut.

| File | What it is |
|---|---|
| `CLAUDE.md` | The leader's instructions. Claude reads it by itself |
| `.claude/agents/` | The researcher, the maker and the editor |
| `checklist.md` | What a good video means to you. Edit this one |
| `footage/` | Put your clips here |
| `outputs/` | Finished videos appear here |
| `hosted/` | A separate version that runs on Anthropic's servers. You can ignore it |

## Start

1. Install the Claude desktop app and sign in. The Code tab needs a paid Claude plan.
2. Open the **Code** tab, choose to work on this computer, and select this folder.
3. Type: `Check my setup and tell me what is missing.`
4. Put a clip in `footage/` and say what you want.

## Finish in CapCut (desktop)

1. Make a new project and import everything in `outputs/<your job>/for-capcut/` except `captions.srt` and `order.txt`.
2. Drag the numbered clips to the timeline in order, with no gaps. Put `music.wav` and `voice.wav` underneath, starting at 0:00.
3. In the top menu choose **Captions > Add Captions** and pick `captions.srt`. Import it once only.
4. Check the first, middle and last caption, then style, adjust and export.

Add captions before you change any cut: they are timed to the clips as delivered.

## Privacy

Footage and outputs are never saved to GitHub. Claude sees still frames and text from your clips. Anything you sync to CapCut's cloud is uploaded to CapCut.
