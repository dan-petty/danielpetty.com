# Design

## Decisions
- **The HTML holds each text and each element, and the script shows or hides them.** The page is complete with no script. The tests of the design base also check the hidden parts.
- **The tags give the type and the repository.** The title gives only the text of the link. The script removes the name of the repository from it, because the name has its own column.
- **A failure has one path.** Each HTTP error, time limit, bad JSON and list with no valid row shows the same mark, and the console gets the cause.
- **Dates only.** The feed gives no time of day, and the page formats the date in UTC.
- **Only the line below the table is a live region.** A screen reader does not read the full table when it comes in.
- **The Node test runs the file that the browser loads.** It gives the script a small stand-in for the elements, so the script needs no export and no module.

## Rejected alternatives
- Put the script in a module with a second file for its logic, as the gallery does: rejected, because the script is small and one file needs one request.
- Show the full title of an item: rejected, because it repeats the repository and takes four lines at 360 px.
- Cut a text with CSS only: rejected, because a screen reader then reads the full text of a bad feed.
- Run a browser in CI: not part of this change. #355 covers it.
