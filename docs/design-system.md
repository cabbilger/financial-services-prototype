# Workbench design system

The shared Workbench header uses the same logo, labels and navigation on every page. The
current page is marked with aria-current="page". Case pages present source evidence,
the finding, verification and trace in that order.

Use the official ISC-licensed Lucide SVGs on their 24px grid. Render at 16px for links and
status labels or 20px for the brand and headings. Use stroke width 2 and currentColor.
Pair each icon with visible text and hide decorative SVGs from assistive technology.
The build inlines SVG markup without icon requests or additional script origins.

| Meaning | Lucide icon |
|---|---|
| Filing | File text |
| Amended filing | File pen line |
| Restatement | History |
| Derived value | Calculator |
| Source evidence | File search |
| Untrusted text | Shield alert |
| Trace step | List tree |
| Pass or Covered | Circle check, green |
| Review or Covered for now | Triangle alert, amber |
| Fail or Short | Octagon X, red |
| External link | Arrow up right |

Use legible text for each status. Color and SVG reinforce the label.
