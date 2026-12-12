# Boundary data licences

The built-in maps are simplified versions of the following data sets.
`scripts/prepare_maps.py` rebuilds them from the originals.

## nepal.json

District and province boundaries from nepal-geojson
(https://github.com/Acesmndr/nepal-geojson), files
`generated-geojson/nepal-with-districts-acesmndr.geojson` and
`generated-geojson/nepal-with-provinces-acesmndr.geojson`. These follow Nepal's
official 2020 map, including Lipulekh, Kalapani and Limpiyadhura.

The MIT License (MIT)

Copyright (c) 2018 Aashish Manandhar

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

## world.json

Country boundaries from Natural Earth (https://www.naturalearthdata.com/),
1:50m Admin 0 countries, which is in the public domain. Converted via the
world-atlas package (https://github.com/topojson/world-atlas, ISC licence).
Natural Earth shows de facto boundaries; borders and names are not an
endorsement of any territorial claim.
