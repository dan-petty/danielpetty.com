## MODIFIED Requirements

### Requirement: Rows that fill the width
The page SHALL put the previews in rows that fill the width of the grid. The tiles of a row SHALL have one height, and each tile SHALL keep the aspect ratio that the tiler's size list gives it before the preview loads; a photo with no entry SHALL keep the ratio 1.5. The last row SHALL fill the width when one more photo of 3:2 would end the row before itself. If not, the last row SHALL have the height that the rows aim at, and it SHALL start at the left.

#### Scenario: Rows of photos
- **WHEN** `justifiedRows` gets the aspect ratios of nine photos, a width of 1000 px, an aim of 200 px and a space of 10 px
- **THEN** each row but the last ends at 1000 px, and its boxes have one height

#### Scenario: A last row that is not full
- **WHEN** `justifiedRows` gets one photo of 3:2, a width of 1000 px and an aim of 200 px
- **THEN** the box is 300 px wide and 200 px high

#### Scenario: The last photo on a phone
- **WHEN** `justifiedRows` gets two photos of 3:2, a width of 358 px, an aim of 180 px and a space of 4 px
- **THEN** each photo is a row of 358 px by 238.67 px
