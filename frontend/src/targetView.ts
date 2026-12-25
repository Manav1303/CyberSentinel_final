export function selectRecords<T extends {target_id: string}>(
  records: T[], targetId: string,
): T[] {
  return targetId ? records.filter(row => row.target_id === targetId) : records;
}
