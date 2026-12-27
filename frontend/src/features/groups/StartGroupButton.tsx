import { UsersRound } from 'lucide-react';
import { Button } from '../../components/Button';
import { useStartGroup } from './useGroup';

interface Props {
  /** Leave out to use the restaurant in the cart. */
  restaurantId?: string;
  /** For a coloured stage. */
  stage?: boolean;
  wide?: boolean;
  onStarted?: () => void;
}

export function StartGroupButton({ restaurantId, stage, wide, onStarted }: Props) {
  const start = useStartGroup(onStarted);
  return (
    <Button
      variant={stage ? 'stage' : 'secondary'}
      wide={wide}
      busy={start.isPending}
      onClick={() => start.mutate(restaurantId)}
      icon={<UsersRound aria-hidden size={20} />}
    >
      Order with friends
    </Button>
  );
}
