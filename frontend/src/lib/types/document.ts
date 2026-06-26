export interface PageInfo {
	index: number;
	width: number;
	height: number;
	rotation: number;
}

export interface SessionResponse {
	session_id: string;
	file_name: string;
	page_count: number;
	pages: PageInfo[];
}
