<script lang="ts">
	import { onMount, onDestroy } from 'svelte';
	import { Canvas, FabricImage, IText, Rect } from 'fabric';
	import type { FabricObject, TPointerEventInfo, TPointerEvent } from 'fabric';
	import type { PDFObject } from '$lib/types/objects';
	import type { Tool } from '$lib/stores/editor';
	import { textToFabric, imageToFabric, drawingToFabric } from '$lib/utils/fabric-helpers';
	import { pushOperation } from '$lib/stores/operations';
	import { setSelection } from '$lib/stores/editor';
	import { activeCanvasCtx, bumpSelection } from '$lib/stores/canvas';
	import { canvasToPdf } from '$lib/utils/coordinates';

	interface Props {
		width: number;
		height: number;
		pageHeight: number;
		scale: number;
		objects: PDFObject[];
		activeTool: Tool;
		pageIndex: number;
	}

	let {
		width,
		height,
		pageHeight,
		scale,
		objects,
		activeTool,
		pageIndex
	}: Props = $props();

	let canvasEl: HTMLCanvasElement;
	let fabricCanvas: Canvas | null = null;
	let objectsLoaded = false;
	let currentTool: Tool = $state('select');

	$effect(() => {
		currentTool = activeTool;
	});

	onMount(async () => {
		fabricCanvas = new Canvas(canvasEl, {
			width,
			height,
			selection: true,
			preserveObjectStacking: true,
			backgroundColor: '#ffffff'
		});

		await loadObjects();
		setupEvents();
	});

	onDestroy(() => {
		activeCanvasCtx.set(null);
		fabricCanvas?.dispose();
		fabricCanvas = null;
	});

	async function loadObjects() {
		if (!fabricCanvas || objectsLoaded) return;

		for (const obj of objects) {
			try {
				let fabricObj: FabricObject | null = null;
				if (obj.type === 'drawing' && obj.drawing) {
					fabricObj = drawingToFabric(obj, pageHeight, scale);
				} else if (obj.type === 'image' && obj.image) {
					fabricObj = await imageToFabric(obj, pageHeight, scale);
				} else if (obj.type === 'text' && obj.text) {
					fabricObj = textToFabric(obj, pageHeight, scale);
				}
				if (fabricObj) {
					fabricCanvas!.add(fabricObj);
				}
			} catch (e) {
				console.error('Failed to load object', obj.id, e);
			}
		}

		fabricCanvas.renderAll();
		objectsLoaded = true;
	}

	function setupEvents() {
		if (!fabricCanvas) return;

		fabricCanvas.on('object:modified', (e) => {
			const obj = e.target;
			if (!obj) return;
			const pdfObj = (obj as any).pdfObject as PDFObject | undefined;
			if (!pdfObj) return;

			const bound = obj.getBoundingRect();
			const newBbox = canvasToPdf(
				{ x: bound.left, y: bound.top, width: bound.width, height: bound.height },
				pageHeight,
				scale
			);

			pushOperation({
				type: 'move',
				target_id: pdfObj.id,
				page_index: pageIndex,
				params: { new_x: newBbox.x, new_y: newBbox.y, new_bbox: newBbox }
			});
			bumpSelection();
		});

		fabricCanvas.on('text:changed', (e) => {
			const obj = e.target;
			if (!obj) return;
			const pdfId = (obj as any).pdfObjectId as string | undefined;
			if (!pdfId) return;

			pushOperation({
				type: 'edit_text',
				target_id: pdfId,
				page_index: pageIndex,
				params: { new_content: (obj as IText).text || '' }
			});
		});

		fabricCanvas.on('selection:created', (e) => {
			const ids = (e.selected || [])
				.map((o) => (o as any).pdfObjectId as string)
				.filter(Boolean);
			setSelection(ids);
			activeCanvasCtx.set({ canvas: fabricCanvas!, scale, pageHeight, pageIndex });
			bumpSelection();
		});

		fabricCanvas.on('selection:updated', (e) => {
			const ids = (e.selected || [])
				.map((o) => (o as any).pdfObjectId as string)
				.filter(Boolean);
			setSelection(ids);
			activeCanvasCtx.set({ canvas: fabricCanvas!, scale, pageHeight, pageIndex });
			bumpSelection();
		});

		fabricCanvas.on('selection:cleared', () => {
			setSelection([]);
			activeCanvasCtx.set(null);
		});

		fabricCanvas.on('mouse:down', (e: TPointerEventInfo<TPointerEvent>) => {
			if (currentTool !== 'text' || e.target || !fabricCanvas) return;

			const pointer = fabricCanvas.getScenePoint(e.e);
			const newText = new IText('Type here', {
				left: pointer.x,
				top: pointer.y,
				fontSize: 14 * scale,
				fill: '#000000',
				fontFamily: 'Helvetica, Arial, sans-serif',
				selectable: true,
				hasControls: true,
				originX: 'left',
				originY: 'top',
				borderColor: '#3b82f6',
				cornerColor: '#3b82f6',
				cornerSize: 6,
				transparentCorners: false,
				padding: 1
			});

			const newId = crypto.randomUUID().slice(0, 12);
			(newText as any).pdfObjectId = newId;

			fabricCanvas.add(newText);
			fabricCanvas.setActiveObject(newText);
			newText.enterEditing();
			newText.selectAll();
			fabricCanvas.renderAll();

			const pdfPos = canvasToPdf(
				{ x: pointer.x, y: pointer.y, width: 100, height: 20 },
				pageHeight,
				scale
			);

			pushOperation({
				type: 'add_text',
				target_id: null,
				page_index: pageIndex,
				params: {
					content: 'Type here',
					bbox: pdfPos,
					font_size: 14,
					font_name: 'helv',
					color: [0, 0, 0],
					_client_id: newId
				}
			});
		});
	}

	$effect(() => {
		if (!fabricCanvas) return;
		fabricCanvas.selection = activeTool === 'select';
		fabricCanvas.forEachObject((obj) => {
			obj.selectable = true;
			obj.evented = true;
		});
		fabricCanvas.defaultCursor = activeTool === 'text' ? 'crosshair' : 'default';
		fabricCanvas.renderAll();
	});

	export function deleteSelected() {
		if (!fabricCanvas) return;
		const active = fabricCanvas.getActiveObjects();
		for (const obj of active) {
			if (obj instanceof IText && obj.isEditing) return;
			const pdfId = (obj as any).pdfObjectId as string | undefined;
			if (pdfId) {
				pushOperation({
					type: 'delete',
					target_id: pdfId,
					page_index: pageIndex,
					params: {}
				});
			}
			fabricCanvas!.remove(obj);
		}
		fabricCanvas.discardActiveObject();
		fabricCanvas.renderAll();
	}

	export function addImageFromUrl(url: string, x: number, y: number, imageId: string) {
		if (!fabricCanvas) return;
		FabricImage.fromURL(url).then((img) => {
			img.set({ left: x, top: y, originX: 'left', originY: 'top' });
			img.scaleToWidth(200 * scale);
			(img as any).pdfObjectId = imageId;
			fabricCanvas!.add(img);
			fabricCanvas!.setActiveObject(img);
			fabricCanvas!.renderAll();

			const bound = img.getBoundingRect();
			const pdfBbox = canvasToPdf(
				{ x: bound.left, y: bound.top, width: bound.width, height: bound.height },
				pageHeight,
				scale
			);

			pushOperation({
				type: 'add_image',
				target_id: null,
				page_index: pageIndex,
				params: { image_id: imageId, bbox: pdfBbox }
			});
		});
	}

	export function getCanvas(): Canvas | null {
		return fabricCanvas;
	}
</script>

<canvas bind:this={canvasEl}></canvas>
