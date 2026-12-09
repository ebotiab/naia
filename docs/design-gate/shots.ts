// A picture of the screen a test is on, for comparing two versions of the visor by eye.
//
//   await shot(page, 'home')
//
// It does nothing unless SHOTS=1, so the tests run as before. With it, each call writes
// `shots/<project>/<name>.png` (SHOTS_DIR chooses another folder than `shots`). The same code
// must give the same file every time, so the picture is taken with everything that moves held
// still, and playwright.config.ts fixes how the browser draws (SHOTS_ARGS).
/// <reference lib="dom" />
import { test, type Page } from '@playwright/test'

const DIR = process.env.SHOTS_DIR ?? 'shots'

/** No animation, no transition, no blinking caret: nothing is caught halfway. */
const STILL = `
  *, *::before, *::after {
    animation: none !important;
    transition: none !important;
    caret-color: transparent !important;
  }
`

export async function shot(page: Page, name: string) {
  if (process.env.SHOTS !== '1') return
  // The picture goes to <view>/<name>.png, and the job that compares pictures looks nowhere else:
  // one that landed deeper, or beside the views, would pass as "unchanged" without being looked at.
  const view = test.info().project.name
  if (!view || /[\\/]/.test(view) || /[\\/]/.test(name)) {
    throw new Error(
      `shot('${name}'): the picture's name and the Playwright project's name ('${view}') must not be empty or contain a slash.`,
    )
  }
  await page.evaluate(async () => {
    await document.fonts.ready
    // Every picture drawn, not only asked for (a broken one stays broken: that is the screen).
    await Promise.all(Array.from(document.images, (image) => image.decode().catch(() => {})))
  })
  await page.screenshot({
    path: `${DIR}/${view}/${name}.png`,
    fullPage: true,
    animations: 'disabled',
    caret: 'hide',
    style: STILL,
  })
}
