// The bank's bird: an Atlantic puffin, drawn by hand as a vector illustration.
// Decorative: the page reads the same without it, so it is hidden from screen readers.
export function Puffin({ className }: { className?: string }) {
  return (
    <svg className={className} viewBox="0 0 240 296" aria-hidden="true" focusable="false">
      <defs>
        <clipPath id="puffin-beak"><path d="M73 53 C52 49 30 66 19 93 C34 101 56 103 73 99 Z" /></clipPath>
        <clipPath id="puffin-body"><path d="M96 30 C132 22 160 44 160 84 C160 100 166 112 178 136 C196 172 202 214 190 246 L216 270 L176 262 C160 268 140 270 124 266 C96 258 76 226 74 186 C72 156 80 132 84 116 C70 110 58 92 58 70 C58 48 74 32 96 30 Z" /></clipPath>
      </defs>

      {/* feet: orange, webbed, drawn first so the body overlaps the legs */}
      <g className="puffin__foot">
        <path d="M112 256 L118 278 L92 290 L128 292 L140 284 L130 256 Z" />
        <path d="M142 256 L150 278 L128 290 L162 292 L174 283 L160 256 Z" />
      </g>
      <g className="puffin__web">
        <path d="M118 278 L108 291 M120 279 L128 292" />
        <path d="M150 278 L143 291 M152 279 L162 292" />
      </g>

      {/* black back, crown and collar */}
      <path className="puffin__back" d="M96 30 C132 22 160 44 160 84 C160 100 166 112 178 136 C196 172 202 214 190 246 L216 270 L176 262 C160 268 140 270 124 266 C96 258 76 226 74 186 C72 156 80 132 84 116 C70 110 58 92 58 70 C58 48 74 32 96 30 Z" />
      <g clipPath="url(#puffin-body)">
        {/* a soft sheen along the crown and nape */}
        <path className="puffin__sheen" d="M100 34 C130 30 152 50 154 84 C154 100 160 114 170 134 C150 112 146 96 146 82 C146 56 128 40 100 34 Z" />
        {/* white breast and belly, with a shadow where it turns under */}
        <path className="puffin__front" d="M98 127 C85 150 80 177 84 205 C88 237 106 259 130 263 C150 265 165 257 171 247 C151 232 137 197 133 161 C131 143 123 131 111 125 Z" />
        <path className="puffin__shade" d="M90 214 C96 240 112 257 132 261 C150 263 164 256 170 247 C162 241 154 231 148 219 C140 240 116 244 90 214 Z" />
        {/* folded wing with feather edges */}
        <path className="puffin__wing" d="M136 130 C170 150 192 198 189 247 C160 238 140 201 134 160 Z" />
        <path className="puffin__feather" d="M146 160 C162 184 172 208 176 236 M156 152 C172 176 182 204 184 232 M140 176 C150 202 160 220 170 238" />
      </g>

      {/* pale face disc with a grey lower cheek */}
      <path className="puffin__face" d="M72 60 C80 43 102 40 119 50 C136 60 141 82 131 98 C121 112 97 115 81 105 C73 99 70 88 71 76 Z" />
      <path className="puffin__cheek" d="M76 92 C84 104 104 108 120 102 C126 99 130 94 132 90 C122 100 96 102 76 92 Z" />

      {/* beak: blue-grey base, pale ridge, orange-red outer plates with grooves */}
      <g clipPath="url(#puffin-beak)">
        <rect className="puffin__beak-red" x="0" y="40" width="80" height="70" />
        <path className="puffin__beak-ridge" d="M58 40 C50 60 52 84 58 110 L64 110 C58 84 56 60 64 40 Z" />
        <path className="puffin__beak-base" d="M64 40 C56 60 58 84 64 110 L80 110 L80 40 Z" />
        <path className="puffin__groove" d="M49 54 C42 70 43 86 48 102 M39 62 C33 76 34 88 38 102" />
        <path className="puffin__gape" d="M19 93 C36 90 54 89 73 90" />
      </g>
      <circle className="puffin__rosette" cx="73" cy="97" r="4.5" />

      {/* eye: dark plate above, red ring, and the crease behind it */}
      <path className="puffin__plate" d="M89 65 L97 51 L103 65 Z" />
      <circle className="puffin__ring" cx="96" cy="71" r="6.5" />
      <circle className="puffin__pupil" cx="96" cy="71" r="3.6" />
      <circle className="puffin__glint" cx="94.6" cy="69.6" r="1.1" />
      <path className="puffin__crease" d="M103 72 C113 73 122 77 128 84" />
    </svg>
  );
}
