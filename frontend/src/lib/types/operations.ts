export type OperationType =
	| 'move'
	| 'resize'
	| 'edit_text'
	| 'change_style'
	| 'add_text'
	| 'add_image'
	| 'delete';

export interface EditOperation {
	type: OperationType;
	target_id: string | null;
	page_index: number;
	params: Record<string, unknown>;
}
