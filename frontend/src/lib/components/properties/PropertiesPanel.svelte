<script lang="ts">
	import { editorStore } from '$lib/stores/editor';
	import { activeCanvasCtx, selectionVersion } from '$lib/stores/canvas';
	import { pushOperation } from '$lib/stores/operations';
	import { canvasToPdf, pdfToCanvas } from '$lib/utils/coordinates';
	import { mapToPdfFontName, hexToNormalizedRgb } from '$lib/utils/fabric-helpers';
	import { IText, type FabricObject } from 'fabric';

	let ctx = $derived($activeCanvasCtx);
	let selectedIds = $derived($editorStore.selectedObjectIds);
	let version = $derived($selectionVersion);
	let isEditing = $state(false);

	let posX = $state(0);
	let posY = $state(0);
	let sizeW = $state(0);
	let sizeH = $state(0);
	let scaleXPct = $state(100);
	let scaleYPct = $state(100);
	let showScale = $state(false);

	let fontSize = $state(12);
	let fontFamily = $state('Helvetica, Arial, sans-serif');
	let isBold = $state(false);
	let isItalic = $state(false);
	let textAlign = $state('left');
	let textColor = $state('#000000');

	let fillColor = $state('#000000');
	let hasFill = $state(false);
	let strokeColor = $state('#000000');
	let hasStroke = $state(false);
	let drawStrokeWidth = $state(1);

	let hasText = $state(false);
	let hasDrawing = $state(false);
	let selectedCount = $state(0);

	$effect(() => {
		const _ids = selectedIds;
		const _ver = version;
		const _editing = isEditing;
		const _ctx = ctx;
		if (_editing || !_ctx || _ids.length === 0) return;
		readProperties();
	});

	function getActiveObjects(): FabricObject[] {
		if (!ctx) return [];
		const active = ctx.canvas.getActiveObject();
		if (!active) return [];
		if ('getObjects' in active && typeof (active as any).getObjects === 'function') {
			return (active as any).getObjects() as FabricObject[];
		}
		return [active];
	}

	function readProperties() {
		if (!ctx) return;
		const objects = getActiveObjects();
		if (objects.length === 0) return;
		selectedCount = objects.length;

		const active = ctx.canvas.getActiveObject()!;
		const bound = active.getBoundingRect();
		const pdfBbox = canvasToPdf(
			{ x: bound.left, y: bound.top, width: bound.width, height: bound.height },
			ctx.pageHeight,
			ctx.scale
		);
		posX = r1(pdfBbox.x);
		posY = r1(pdfBbox.y);
		sizeW = r1(pdfBbox.width);
		sizeH = r1(pdfBbox.height);

		if (objects.length === 1) {
			const pdfObj = (objects[0] as any).pdfObject;
			if (pdfObj) {
				showScale = true;
				scaleXPct = Math.round((pdfBbox.width / pdfObj.bbox.width) * 100);
				scaleYPct = Math.round((pdfBbox.height / pdfObj.bbox.height) * 100);
			} else {
				showScale = false;
			}
		} else {
			showScale = false;
		}

		hasText = objects.some((o) => o instanceof IText);
		hasDrawing = objects.some((o) => (o as any).pdfObject?.type === 'drawing');

		if (hasText) {
			const first = objects.find((o) => o instanceof IText) as IText;
			fontSize = r1((first.fontSize || 12) / ctx.scale);
			fontFamily = first.fontFamily || 'Helvetica, Arial, sans-serif';
			isBold = first.fontWeight === 'bold';
			isItalic = first.fontStyle === 'italic';
			textAlign = first.textAlign || 'left';
			textColor = toHex(first.fill);
		}

		if (hasDrawing) {
			const first = objects.find((o) => (o as any).pdfObject?.type === 'drawing')!;
			const f = first.fill;
			hasFill = !!f && f !== 'transparent';
			fillColor = hasFill ? toHex(f) : '#000000';
			const s = first.stroke;
			hasStroke = !!s && s !== 'transparent';
			strokeColor = hasStroke ? toHex(s) : '#000000';
			drawStrokeWidth = r1((first.strokeWidth || 0) / ctx.scale);
		}
	}

	function r1(n: number): number {
		return Math.round(n * 10) / 10;
	}

	function toHex(c: unknown): string {
		if (typeof c === 'string') {
			if (c.startsWith('#')) return c.length >= 7 ? c.slice(0, 7) : c;
			const m = c.match(/[\d.]+/g);
			if (m && m.length >= 3) {
				const [r, g, b] = m.map((v: string) => Math.round(parseFloat(v)));
				return (
					'#' +
					r.toString(16).padStart(2, '0') +
					g.toString(16).padStart(2, '0') +
					b.toString(16).padStart(2, '0')
				);
			}
		}
		return '#000000';
	}

	// -- Position & Size --
	function onPositionChange() {
		if (!ctx) return;
		const active = ctx.canvas.getActiveObject();
		if (!active) return;
		const bound = active.getBoundingRect();
		const curPdf = canvasToPdf(
			{ x: bound.left, y: bound.top, width: bound.width, height: bound.height },
			ctx.pageHeight,
			ctx.scale
		);
		const dx = ((posX || 0) - curPdf.x) * ctx.scale;
		const dy = ((posY || 0) - curPdf.y) * ctx.scale;
		if (Math.abs(dx) < 0.01 && Math.abs(dy) < 0.01) return;
		active.set({ left: (active.left || 0) + dx, top: (active.top || 0) + dy });
		active.setCoords();
		ctx.canvas.renderAll();
		pushMoveOps();
	}

	function onSizeChange() {
		if (!ctx) return;
		const active = ctx.canvas.getActiveObject();
		if (!active) return;
		const bound = active.getBoundingRect();
		const curPdf = canvasToPdf(
			{ x: bound.left, y: bound.top, width: bound.width, height: bound.height },
			ctx.pageHeight,
			ctx.scale
		);
		const sx = (sizeW || 1) / (curPdf.width || 1);
		const sy = (sizeH || 1) / (curPdf.height || 1);
		if (Math.abs(sx - 1) < 0.001 && Math.abs(sy - 1) < 0.001) return;
		active.set({
			scaleX: (active.scaleX || 1) * sx,
			scaleY: (active.scaleY || 1) * sy
		});
		active.setCoords();
		ctx.canvas.renderAll();
		pushResizeOps();
	}

	function pushMoveOps() {
		if (!ctx) return;
		for (const obj of getActiveObjects()) {
			const id = (obj as any).pdfObjectId as string;
			if (!id) continue;
			const b = obj.getBoundingRect();
			const nb = canvasToPdf(
				{ x: b.left, y: b.top, width: b.width, height: b.height },
				ctx.pageHeight,
				ctx.scale
			);
			pushOperation({
				type: 'move',
				target_id: id,
				page_index: ctx.pageIndex,
				params: { new_x: nb.x, new_y: nb.y, new_bbox: nb }
			});
		}
	}

	function pushResizeOps() {
		if (!ctx) return;
		for (const obj of getActiveObjects()) {
			const id = (obj as any).pdfObjectId as string;
			if (!id) continue;
			const b = obj.getBoundingRect();
			const nb = canvasToPdf(
				{ x: b.left, y: b.top, width: b.width, height: b.height },
				ctx.pageHeight,
				ctx.scale
			);
			pushOperation({
				type: 'resize',
				target_id: id,
				page_index: ctx.pageIndex,
				params: { new_bbox: nb }
			});
		}
	}

	// -- Text --
	function onFontSizeChange() {
		applyText((o) => o.set('fontSize', (fontSize || 12) * ctx!.scale));
	}

	function onFontFamilyChange() {
		applyText((o) => o.set('fontFamily', fontFamily));
	}

	function toggleBold() {
		isBold = !isBold;
		applyText((o) => o.set('fontWeight', isBold ? 'bold' : 'normal'));
	}

	function toggleItalic() {
		isItalic = !isItalic;
		applyText((o) => o.set('fontStyle', isItalic ? 'italic' : 'normal'));
	}

	function setAlign(a: string) {
		textAlign = a;
		applyText((o) => o.set('textAlign', a));
	}

	function onTextColorChange() {
		applyText((o) => o.set('fill', textColor));
	}

	function applyText(fn: (o: IText) => void) {
		if (!ctx) return;
		const objs = getActiveObjects().filter((o) => o instanceof IText) as IText[];
		for (const o of objs) {
			fn(o);
			const id = (o as any).pdfObjectId as string;
			if (id) {
				pushOperation({
					type: 'change_style',
					target_id: id,
					page_index: ctx.pageIndex,
					params: {
						font_size: (o.fontSize || 12) / ctx.scale,
						color: hexToNormalizedRgb((o.fill as string) || '#000000'),
						font_name: mapToPdfFontName(o.fontFamily || '')
					}
				});
			}
		}
		ctx.canvas.renderAll();
	}

	// -- Drawing --
	function toggleFill() {
		hasFill = !hasFill;
		applyDraw((o) => o.set('fill', hasFill ? fillColor : 'transparent'));
	}

	function onFillChange() {
		if (!hasFill) return;
		applyDraw((o) => o.set('fill', fillColor));
	}

	function toggleStroke() {
		hasStroke = !hasStroke;
		applyDraw((o) => o.set('stroke', hasStroke ? strokeColor : 'transparent'));
	}

	function onStrokeChange() {
		if (!hasStroke) return;
		applyDraw((o) => o.set('stroke', strokeColor));
	}

	function onStrokeWidthChange() {
		applyDraw((o) => o.set('strokeWidth', (drawStrokeWidth || 0) * ctx!.scale));
	}

	function applyDraw(fn: (o: FabricObject) => void) {
		if (!ctx) return;
		const objs = getActiveObjects().filter((o) => (o as any).pdfObject?.type === 'drawing');
		for (const o of objs) fn(o);
		ctx.canvas.renderAll();
	}

	const inputCls =
		'w-full rounded border border-gray-300 bg-white px-1.5 py-1 text-xs focus:border-blue-400 focus:outline-none';
	const btnBase = 'rounded border px-2 py-1 text-xs';
	const btnOn = 'bg-blue-100 border-blue-400 text-blue-700';
	const btnOff = 'border-gray-300 text-gray-600 hover:bg-gray-50';
</script>

<div
	class="flex h-full w-64 flex-col overflow-y-auto border-l border-gray-200 bg-white/95 shadow-lg backdrop-blur-sm"
>
	<h3
		class="sticky top-0 z-10 border-b border-gray-100 bg-white/95 px-4 pb-2 pt-4 text-xs font-semibold uppercase tracking-wider text-gray-500"
	>
		Properties
	</h3>

	<div class="space-y-4 p-4">
		<p class="text-xs text-gray-400">
			{selectedCount}
			{selectedCount === 1 ? 'object' : 'objects'} selected
		</p>

		<!-- Position -->
		<fieldset>
			<legend class="mb-1.5 text-xs font-medium text-gray-500">Position</legend>
			<div class="grid grid-cols-2 gap-2">
				<label class="block">
					<span class="mb-0.5 block text-[10px] text-gray-400">X</span>
					<input
						type="number"
						bind:value={posX}
						onchange={onPositionChange}
						onfocus={() => (isEditing = true)}
						onblur={() => (isEditing = false)}
						step="1"
						class={inputCls}
					/>
				</label>
				<label class="block">
					<span class="mb-0.5 block text-[10px] text-gray-400">Y</span>
					<input
						type="number"
						bind:value={posY}
						onchange={onPositionChange}
						onfocus={() => (isEditing = true)}
						onblur={() => (isEditing = false)}
						step="1"
						class={inputCls}
					/>
				</label>
			</div>
		</fieldset>

		<!-- Size -->
		<fieldset>
			<legend class="mb-1.5 text-xs font-medium text-gray-500">Size</legend>
			<div class="grid grid-cols-2 gap-2">
				<label class="block">
					<span class="mb-0.5 block text-[10px] text-gray-400">W</span>
					<input
						type="number"
						bind:value={sizeW}
						onchange={onSizeChange}
						onfocus={() => (isEditing = true)}
						onblur={() => (isEditing = false)}
						step="1"
						min="1"
						class={inputCls}
					/>
				</label>
				<label class="block">
					<span class="mb-0.5 block text-[10px] text-gray-400">H</span>
					<input
						type="number"
						bind:value={sizeH}
						onchange={onSizeChange}
						onfocus={() => (isEditing = true)}
						onblur={() => (isEditing = false)}
						step="1"
						min="1"
						class={inputCls}
					/>
				</label>
			</div>
			{#if showScale}
				<p class="mt-1 text-[10px] text-gray-400">
					Scale: {scaleXPct === scaleYPct ? `${scaleXPct}%` : `${scaleXPct}% × ${scaleYPct}%`}
				</p>
			{/if}
		</fieldset>

		<!-- Text -->
		{#if hasText}
			<div class="border-t border-gray-100 pt-3">
				<p class="mb-2 text-xs font-medium text-gray-500">Text</p>

				<label class="mb-2 block">
					<span class="mb-0.5 block text-[10px] text-gray-400">Font</span>
					<select bind:value={fontFamily} onchange={onFontFamilyChange} class={inputCls}>
						<option value="Helvetica, Arial, sans-serif">Helvetica</option>
						<option value="Courier New, monospace">Courier</option>
						<option value="Times New Roman, serif">Times</option>
					</select>
				</label>

				<label class="mb-2 block">
					<span class="mb-0.5 block text-[10px] text-gray-400">Size</span>
					<input
						type="number"
						bind:value={fontSize}
						onchange={onFontSizeChange}
						onfocus={() => (isEditing = true)}
						onblur={() => (isEditing = false)}
						step="0.5"
						min="1"
						max="200"
						class={inputCls}
					/>
				</label>

				<div class="mb-2 flex gap-1">
					<button
						onclick={toggleBold}
						class="{btnBase} font-bold {isBold ? btnOn : btnOff}"
						title="Bold"
					>
						B
					</button>
					<button
						onclick={toggleItalic}
						class="{btnBase} italic {isItalic ? btnOn : btnOff}"
						title="Italic"
					>
						I
					</button>
				</div>

				<div class="mb-2 flex gap-1">
					<button
						onclick={() => setAlign('left')}
						class="{btnBase} {textAlign === 'left' ? btnOn : btnOff}"
						title="Align left"
					>
						<svg viewBox="0 0 16 16" class="h-3.5 w-3.5" fill="currentColor">
							<rect x="1" y="2.5" width="14" height="2" rx="0.5" />
							<rect x="1" y="7" width="9" height="2" rx="0.5" />
							<rect x="1" y="11.5" width="12" height="2" rx="0.5" />
						</svg>
					</button>
					<button
						onclick={() => setAlign('center')}
						class="{btnBase} {textAlign === 'center' ? btnOn : btnOff}"
						title="Align center"
					>
						<svg viewBox="0 0 16 16" class="h-3.5 w-3.5" fill="currentColor">
							<rect x="1" y="2.5" width="14" height="2" rx="0.5" />
							<rect x="3.5" y="7" width="9" height="2" rx="0.5" />
							<rect x="2" y="11.5" width="12" height="2" rx="0.5" />
						</svg>
					</button>
					<button
						onclick={() => setAlign('right')}
						class="{btnBase} {textAlign === 'right' ? btnOn : btnOff}"
						title="Align right"
					>
						<svg viewBox="0 0 16 16" class="h-3.5 w-3.5" fill="currentColor">
							<rect x="1" y="2.5" width="14" height="2" rx="0.5" />
							<rect x="6" y="7" width="9" height="2" rx="0.5" />
							<rect x="3" y="11.5" width="12" height="2" rx="0.5" />
						</svg>
					</button>
					<button
						onclick={() => setAlign('justify')}
						class="{btnBase} {textAlign === 'justify' ? btnOn : btnOff}"
						title="Justify"
					>
						<svg viewBox="0 0 16 16" class="h-3.5 w-3.5" fill="currentColor">
							<rect x="1" y="2.5" width="14" height="2" rx="0.5" />
							<rect x="1" y="7" width="14" height="2" rx="0.5" />
							<rect x="1" y="11.5" width="14" height="2" rx="0.5" />
						</svg>
					</button>
				</div>

				<label class="flex items-center gap-2">
					<span class="text-[10px] text-gray-400">Color</span>
					<input
						type="color"
						bind:value={textColor}
						onchange={onTextColorChange}
						class="h-6 w-6 cursor-pointer rounded border border-gray-300"
					/>
					<span class="text-[10px] text-gray-400">{textColor}</span>
				</label>
			</div>
		{/if}

		<!-- Drawing -->
		{#if hasDrawing}
			<div class="border-t border-gray-100 pt-3">
				<p class="mb-2 text-xs font-medium text-gray-500">Shape</p>

				<div class="mb-2 flex items-center gap-2">
					<label class="flex items-center gap-1">
						<input
							type="checkbox"
							checked={hasFill}
							onchange={toggleFill}
							class="h-3 w-3 rounded"
						/>
						<span class="text-[10px] text-gray-400">Fill</span>
					</label>
					{#if hasFill}
						<input
							type="color"
							bind:value={fillColor}
							onchange={onFillChange}
							class="h-5 w-5 cursor-pointer rounded border border-gray-300"
						/>
						<span class="text-[10px] text-gray-400">{fillColor}</span>
					{/if}
				</div>

				<div class="mb-2 flex items-center gap-2">
					<label class="flex items-center gap-1">
						<input
							type="checkbox"
							checked={hasStroke}
							onchange={toggleStroke}
							class="h-3 w-3 rounded"
						/>
						<span class="text-[10px] text-gray-400">Stroke</span>
					</label>
					{#if hasStroke}
						<input
							type="color"
							bind:value={strokeColor}
							onchange={onStrokeChange}
							class="h-5 w-5 cursor-pointer rounded border border-gray-300"
						/>
						<span class="text-[10px] text-gray-400">{strokeColor}</span>
					{/if}
				</div>

				<label class="block">
					<span class="mb-0.5 block text-[10px] text-gray-400">Stroke width</span>
					<input
						type="number"
						bind:value={drawStrokeWidth}
						onchange={onStrokeWidthChange}
						onfocus={() => (isEditing = true)}
						onblur={() => (isEditing = false)}
						step="0.5"
						min="0"
						class={inputCls}
					/>
				</label>
			</div>
		{/if}
	</div>
</div>
